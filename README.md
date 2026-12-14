# CleanShare for iOS

**English** · [繁體中文](./README.zh-TW.md)

I built CleanShare so you can share a post without accidentally revealing a social media account you’d prefer to keep private.

Some Facebook, Instagram, and Threads links can give the recipient clues about which account shared a post. CleanShare reduces that risk by expanding supported short links and removing known tracking parameters while keeping the information needed to open the post.

CleanShare only reads your clipboard when you run it. It doesn’t appear in the Share Sheet.

**v1.0.0 passed on-device iOS testing** with links from all three platforms. CleanShare copied and displayed each cleaned URL, and each link opened the original content.

## Install once

Download [CleanShare.shortcut](https://github.com/nbswords/cleanshare-ios/releases/latest/download/CleanShare.shortcut). Open it in the Files app on your iPhone and tap **Add Shortcut**. If you already have an older version, choose **Replace**.

## How to share a clean link

Copy a link, tap **CleanShare** in the Shortcuts app, then paste it into your message. Once the cleaned link appears, it’s already on your clipboard.

```mermaid
flowchart TD
    A["Copy one link from Facebook, Instagram or Threads"] --> B["Open Shortcuts and tap CleanShare"]
    B --> C["CleanShare reads the clipboard<br/>and expands short links if needed"]
    C --> D{"Can it clean the link?"}
    D -->|Yes| E["CleanShare removes tracking parameters,<br/>copies the result and displays it"]
    E --> F["Paste the link into your message"]
    D -->|No| G["The clipboard stays unchanged"]
    G --> H["Open the original post in your browser,<br/>copy its URL and run CleanShare again"]
    classDef success fill:#dcfce7,stroke:#15803d,color:#14532d
    classDef retry fill:#fef3c7,stroke:#b45309,color:#78350f
    class F success
    class H retry
```

## Supported links

| Platform | Supported links | What CleanShare keeps |
| --- | --- | --- |
| Facebook | Posts, group posts, photos, Reels, videos | Post and author IDs, photo IDs, album parameters |
| Instagram | Posts, carousels, Reels, profiles | Post code, selected slide, account path |
| Threads | Posts on threads.com and threads.net | Author handle and post code |

Copy one URL at a time. An image file may lack a link to the original post.

CleanShare processes direct links on your device. For supported short links, it uses the iOS **Expand URL** action to contact the platform.

**Cleaning a link can’t guarantee anonymity.** If you share your own profile or a post you wrote, the page itself can still identify your account. CleanShare doesn’t change who can view the content.

## Build and verify

On Windows, install Python and [uv](https://docs.astral.sh/uv/), then run these commands from the repository root.

```powershell
python src/build.py
uv run --no-project --with lzfse==0.4.2.post1 python tests/check.py
```

The build writes only `build/CleanShare.unsigned.shortcut`. The test script unpacks the signed shortcut in the repository root, compares its actions with the build, and uses Windows ICU to simulate the clipboard workflow.

After changing the workflow, sign the new build separately. Save it as `build/CleanShare.candidate.shortcut` and append `--candidate` to the test command above. Replace the signed shortcut in the repository root only after the tests pass.

See the [verification notes and limitations](docs/verification.md) (Traditional Chinese). The original shortcuts, specification, and records containing real share links stay in the local `local/` directory and are excluded from Git.
