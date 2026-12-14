# CleanShare for iOS

[繁體中文](./README.md) · **English**

**Share a post with less risk of revealing your private account.**

Sometimes you want to send a Reel to a work chat without telling everyone which account you use after hours. That’s why I built CleanShare, an iOS shortcut that removes sharing identifiers from Facebook, Instagram, and Threads links.

[Download CleanShare](https://github.com/nbswords/cleanshare-ios/releases/latest/download/CleanShare.shortcut) · [Installation](#install-once) · [Test results in Traditional Chinese](docs/verification.md)

## What CleanShare does

- **Recognizes all three platforms.** Copy a link, run CleanShare, and paste. The shortcut displays the result and puts it on your clipboard automatically.
- **Finds the post behind a short link.** A URL can carry a sharing code in its path even when there’s no question mark. CleanShare uses the built-in iOS **Expand URL** action to follow redirects without opening a web view.
- **Keeps the details that matter.** It strips known tracking parameters while preserving Facebook post and photo IDs and the selected slide in an Instagram carousel link.
- **Leaves your clipboard intact if cleaning fails.** If a short link stays unresolved, leads to a different platform, or points to an unsupported page, CleanShare won’t overwrite the original.

CleanShare uses native Shortcuts actions. You don’t need another app, a new account, or a third-party link cleaning service. Direct links are processed on your device. Only supported short links need a network connection to expand.

## Before and after

These examples use fictional links with the domains omitted. If you share the third photo in an Instagram carousel, CleanShare removes `igsh` and keeps `img_index=3`.

| Platform | What you copy | What you paste |
| --- | --- | --- |
| Instagram | `/p/Demo/?img_index=3&igsh=XYZ` | `/p/Demo/?img_index=3` |
| Facebook | `/story.php?story_fbid=123&id=456&mibextid=XYZ` | `/story.php?story_fbid=123&id=456` |
| Threads | `/share/Demo` | `/@example/post/ABC` |

In the Threads example, the handle belongs to the post’s author. CleanShare keeps that handle and drops the code generated for this share.

## Install once

Download [CleanShare.shortcut](https://github.com/nbswords/cleanshare-ios/releases/latest/download/CleanShare.shortcut). Open it in the Files app on your iPhone and tap **Add Shortcut**. If you already have an older version, choose **Replace**.

## How to share a clean link

CleanShare reads the clipboard only when you run it. It doesn’t appear in the Share Sheet. Copy one URL, then open the Shortcuts app and run **CleanShare**. On-screen messages are in Traditional Chinese.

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

Supported short links include Facebook’s `/share/p/`, `/share/r/`, `/share/v/` and `fb.watch`, Instagram’s `/share/`, and Threads’ `/share/` and `/t/`. CleanShare checks that the final URL belongs to the original platform.

**Cleaning a link can’t guarantee anonymity.** If you share your own profile or a post you wrote, the page itself can still identify your account. CleanShare doesn’t change who can view the content.

## Build and verify

Version 1.0.0 passed on-device iOS tests across all three platforms. Version 1.0.1 changed one error message and passed 822 automated cases. In a separate check, all seven live links led to the same content before and after cleaning.

On Windows, install Python and [uv](https://docs.astral.sh/uv/), then run these commands from the repository root.

```powershell
python src/build.py
uv run --no-project --with lzfse==0.4.2.post1 python tests/check.py
```

The build writes only `build/CleanShare.unsigned.shortcut`. The test script unpacks the signed shortcut in the repository root, compares its actions with the build, and uses Windows ICU to simulate the clipboard workflow.

After changing the workflow, sign the new build separately. Save it as `build/CleanShare.candidate.shortcut` and append `--candidate` to the test command above. Replace the signed shortcut in the repository root only after the tests pass.

See the [verification notes and limitations](docs/verification.md) (Traditional Chinese). The original shortcuts, specification, and records containing real share links stay in the local `local/` directory and are excluded from Git.
