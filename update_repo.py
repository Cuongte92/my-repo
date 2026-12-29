import urllib.request
import json
import os
import sys
import re

TARGET_APPS = [
    {
        "target_repo": "Apollo-Reborn/Apollo-Reborn",
        "bundle_id": "com.christianselig.Apollo",
        "prefer_exact": r"^apollo-reborn-[\d.]+\.ipa$"
    },
    {
        "target_repo": "Cuongte92/TeleGrab-Pro",
        "bundle_id": "com.telegrab.pro",
        "prefer_exact": r"^telegrab-pro-unsigned\.ipa$"
    },
    {
        "target_repo": "mikevillarroel/buildbox-ios",
        "bundle_id": "com.mikevillarroel.buildbox"
    },
    {
        "target_repo": "marioparaschiv/unbound",
        "bundle_id": "com.hammerandchisel.discord"
    },
    {
        "target_repo": "mxhm11cr/LinuxRunner",
        "bundle_id": "dev.linuxrunner.app.U4VR236UMH"
    },
    {
        "target_repo": "FrizzleM/SideInstaller",
        "bundle_id": "com.frizzlem.sideinstaller"
    },
    {
        "target_repo": "minh-ton/reynard-browser",
        "bundle_id": "com.minhton.reynard",
        "prefer_exact": r"^reynard\.ipa$"
    },
    {
        "target_repo": "Cuongte92/buildbox-geminiupdate",
        "bundle_id": "geminiupdate.buildbox.com",
        "prefer_exact": r"^geminichat-unsigned\.ipa$"
    }
]

JSON_FILE = "apps.json"

def fetch_latest_ipa_release(repo, prefer_pattern=None, max_pages=3):
    headers = {'User-Agent': 'ESign-Update-Bot'}
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers['Authorization'] = f'Bearer {token}'

    scanned_count = 0

    for page in range(1, max_pages + 1):
        url = f"https://api.github.com/repos/{repo}/releases?per_page=50&page={page}"
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as response:
            releases = json.loads(response.read().decode())

        if not releases:
            break

        for release in releases:
            scanned_count += 1
            if release.get("draft"):
                continue

            ipa_assets = [
                a for a in release.get("assets", [])
                if a.get("name", "").lower().endswith((".ipa", ".tipa"))
            ]
            if not ipa_assets:
                continue

            # Nếu có quy tắc ưu tiên tên file (ví dụ bản Apollo chuẩn đầy đủ extension)
            if prefer_pattern:
                for a in ipa_assets:
                    if re.match(prefer_pattern, a.get("name", "").lower()):
                        return release, a, scanned_count

            return release, ipa_assets[0], scanned_count

    return None, None, scanned_count

def clean_version(tag_name, asset_name=""):
    # Ưu tiên bắt format discord-357.0... từ tag hoặc tên file
    for text in (tag_name, asset_name):
        match = re.search(r'discord[-_v]*(\d+\.\d+(?:\.\d+)?)', text, re.IGNORECASE)
        if match:
            return match.group(1)
    cleaned = tag_name.lstrip("vV")
    if cleaned:
        return cleaned
    match_asset = re.search(r'(\d+\.\d+(?:\.\d+)?)', asset_name)
    return match_asset.group(1) if match_asset else "1.0.0"

def main():
    if not os.path.exists(JSON_FILE):
        print(f"Không tìm thấy file {JSON_FILE}!")
        sys.exit(1)

    with open(JSON_FILE, "r", encoding="utf-8") as f:
        repo_data = json.load(f)

    any_updated = False

    for target in TARGET_APPS:
        repo_name = target["target_repo"]
        bundle_id = target["bundle_id"]
        prefer_pattern = target.get("prefer_exact")

        print(f"\n--- Đang kiểm tra repo: {repo_name} ---")
        try:
            release, ipa_asset, scanned = fetch_latest_ipa_release(repo_name, prefer_pattern)
        except Exception as e:
            print(f"Bỏ qua {repo_name} do lỗi lấy release: {e}")
            continue

        if not release or not ipa_asset:
            print(f"Cảnh báo: Không tìm thấy file .ipa/.tipa trong {scanned} release gần nhất của {repo_name}.")
            continue

        raw_tag = release.get("tag_name", "")
        asset_name = ipa_asset.get("name", "")
        version = clean_version(raw_tag, asset_name)
        pub_date = (release.get("published_at") or "").split("T")[0]
        ipa_url = ipa_asset.get("browser_download_url")
        size = ipa_asset.get("size", 0)
        pre_tag = " [Pre-release]" if release.get("prerelease") else ""

        print(f"Tag: {raw_tag}{pre_tag} (đã quét {scanned} release)")
        print(f"Chọn file: {asset_name} | Version: {version}")

        for app in repo_data.get("apps", []):
            if app.get("bundleIdentifier") == bundle_id:
                if app.get("version") == version and app.get("downloadURL") == ipa_url:
                    print(f"App {bundle_id} đã ở bản mới nhất ({version}).")
                else:
                    app["version"] = version
                    if pub_date:
                        app["versionDate"] = pub_date
                    app["downloadURL"] = ipa_url
                    if size > 0:
                        app["size"] = size
                    any_updated = True
                    print(f"Cập nhật thành công {bundle_id} lên v{version}!")
                break

    if any_updated:
        with open(JSON_FILE, "w", encoding="utf-8") as f:
            json.dump(repo_data, f, indent=2, ensure_ascii=False)
        print("\nĐã ghi đè dữ liệu mới vào apps.json.")
    else:
        print("\nKhông có thay đổi nào cần cập nhật.")

if __name__ == "__main__":
    main()
