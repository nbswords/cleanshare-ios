# CleanShare for iOS

**English** · [繁體中文](./README.zh-TW.md)

CleanShare is an iOS shortcut that removes tracking parameters from Facebook, Instagram, and Threads links. It reads your clipboard when you run it and doesn’t appear in the Share Sheet.

**v1.0.0 passed on-device iOS testing** with links from all three platforms. CleanShare copied and displayed each cleaned URL, and each link opened the original content.

## Install and use

1. Download [CleanShare.shortcut](./CleanShare.shortcut). Open it in the Files app on your iPhone and tap **Add Shortcut**. If you already have an older version, choose **Replace**.
2. Copy one post URL from a social app and run **CleanShare**.
3. CleanShare copies the cleaned URL to your clipboard and displays it. If it can’t recognize the link, your clipboard stays unchanged.

| Platform | Supported links | What CleanShare keeps |
| --- | --- | --- |
| Facebook | Posts, group posts, photos, Reels, videos | Post and author IDs, photo IDs, album parameters |
| Instagram | Posts, carousels, Reels, profiles | Post code, selected slide, account path |
| Threads | Posts on threads.com and threads.net | Author handle and post code |

Copy one URL at a time. An image file may lack a link to the original post.

CleanShare processes direct links on your device. For supported short links, it uses the iOS **Expand URL** action to contact the platform. Removing tracking parameters doesn’t guarantee anonymity or change who can view the post.

## Build and verify

On Windows, install Python and [uv](https://docs.astral.sh/uv/), then run these commands from the repository root.

```powershell
python src/build.py
uv run --no-project --with lzfse==0.4.2.post1 python tests/check.py
```

The build writes only `build/CleanShare.unsigned.shortcut`. The test script unpacks the signed shortcut in the repository root, compares its actions with the build, and uses Windows ICU to simulate the clipboard workflow.

After changing the workflow, sign the new build separately. Save it as `build/CleanShare.candidate.shortcut` and append `--candidate` to the test command above. Replace the signed shortcut in the repository root only after the tests pass.

See the [verification notes and limitations](docs/verification.md) (Traditional Chinese). The original shortcuts, specification, and records containing real share links stay in the local `local/` directory and are excluded from Git.
