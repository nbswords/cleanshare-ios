# CleanShare for iOS

**繁體中文** · [English](./README.en.md)

**分享貼文，減少私人帳號曝光的機會。**

把一支 Reel 傳到工作群組時，你可能只想分享影片，卻不想讓同事知道你的私人帳號。這就是我做 CleanShare 的原因。它用一個 iOS 捷徑，協助你將 Facebook、Instagram 和 Threads 的分享網址去識別化。

[下載最新版 CleanShare](https://github.com/nbswords/cleanshare-ios/releases/latest/download/CleanShare.shortcut) · [安裝與使用](#首次安裝) · [測試紀錄](docs/verification.md)

## CleanShare 幫你做什麼？

- **自動辨識三個平台。** 複製連結、啟動 CleanShare，再直接貼上。捷徑會顯示清理結果，不必選平台或再按一次複製。
- **找出短網址指向的貼文。** 有些分享代碼藏在網址路徑裡，即使沒有問號也可能帶有分享資訊。CleanShare 會用 iOS 內建的「展開 URL」取得目的地，全程不用開啟網頁檢視。
- **保留你想分享的內容。** 移除已知追蹤參數時，保留 Facebook 的貼文與相片識別碼，以及 Instagram 輪播網址中的指定照片位置。
- **清理失敗時保留原文。** 如果短網址無法展開、轉到其他平台，或找不到支援的內容格式，捷徑不會覆寫剪貼簿。

只用 iOS 原生捷徑動作，不必另外安裝 App、註冊帳號或把網址交給第三方清理服務。一般連結在手機上處理，只有支援的短網址需要連網展開。

## 清理前後

以下以虛構網址示範，省略網域。假設你分享的是 Instagram 輪播貼文的第三張照片，CleanShare 會移除 `igsh`，保留 `img_index=3`。

| 平台 | 複製的連結 | 清理後貼上的連結 |
| --- | --- | --- |
| Instagram | `/p/Demo/?img_index=3&igsh=XYZ` | `/p/Demo/?img_index=3` |
| Facebook | `/story.php?story_fbid=123&id=456&mibextid=XYZ` | `/story.php?story_fbid=123&id=456` |
| Threads | `/share/Demo` | `/@example/post/ABC` |

Threads 範例中的作者名稱來自原始貼文。捷徑會保留貼文作者的資訊，移除這次分享使用的短網址代碼。

## 首次安裝

下載 [CleanShare.shortcut](https://github.com/nbswords/cleanshare-ios/releases/latest/download/CleanShare.shortcut)，在 iPhone 的「檔案」App 開啟並加入捷徑。若已有舊版，選擇取代。

## 如何分享乾淨的連結

CleanShare 只讀取執行當下的剪貼簿，不會出現在分享選單。請先複製一個網址，再打開「捷徑」App，啟動 **CleanShare**。

```mermaid
flowchart TD
    A["在 Facebook、Instagram 或 Threads<br/>複製一個連結"] --> B["打開「捷徑」App，啟動 CleanShare"]
    B --> C["CleanShare 讀取剪貼簿<br/>需要時自動展開短網址"]
    C --> D{"能清理這個連結嗎？"}
    D -->|可以| E["CleanShare 移除追蹤參數<br/>將結果寫回剪貼簿並顯示網址"]
    E --> F["直接把連結貼到訊息裡"]
    D -->|無法清理| G["保留剪貼簿原本的內容"]
    G --> H["用瀏覽器開啟原始貼文<br/>複製網址後再啟動 CleanShare"]
    classDef success fill:#dcfce7,stroke:#15803d,color:#14532d
    classDef retry fill:#fef3c7,stroke:#b45309,color:#78350f
    class F success
    class H retry
```

## 支援的連結

| 平台 | 支援的連結範例 | 保留的資訊 |
| --- | --- | --- |
| Facebook | 貼文、社團貼文、照片、Reels、影片 | 貼文與作者 ID、照片 ID、相簿參數 |
| Instagram | 貼文、輪播照片、Reels、個人頁 | 貼文代碼、輪播位置、帳號路徑 |
| Threads | threads.com 和 threads.net 貼文 | 作者和貼文代碼 |

請複製網址。圖片檔本身不一定包含原始貼文連結。目前一次只處理一個網址。

可自動展開 Facebook 的 `/share/p/`、`/share/r/`、`/share/v/` 和 `fb.watch`，以及 Instagram 的 `/share/`、Threads 的 `/share/` 和 `/t/` 等短網址。捷徑會檢查最終網址是否仍屬於原平台。

**網址去識別化無法保證匿名。** 如果你分享自己的個人頁面或自己發的貼文，對方仍可能從頁面上看到你的帳號。CleanShare 也不會改變內容的存取權限。

## 建置與驗證

v1.0.0 已通過三個平台的 iOS 實機測試。v1.0.1 只調整一則錯誤提示，通過 822 個自動化案例。另以七個真實分享連結比對清理前後的頁面，皆指向相同內容。詳見[測試範圍與限制](docs/verification.md)。

在 Windows 上安裝 Python 和 [uv](https://docs.astral.sh/uv/)，從專案根目錄執行以下指令。

```powershell
python src/build.py
uv run --no-project --with lzfse==0.4.2.post1 python tests/check.py
```

建置只會產生 `build/CleanShare.unsigned.shortcut`。測試會解開根目錄的已簽署檔，比對動作內容，再使用 Windows ICU 模擬剪貼簿流程。

修改流程後，需另行簽署新版。將簽署結果放在 `build/CleanShare.candidate.shortcut`，以相同測試指令加上 `--candidate` 驗證，通過後再取代根目錄的安裝檔。

原始捷徑、規格書與含實際網址的紀錄只保留在本機 `local/`。
