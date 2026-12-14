# CleanShare for iOS

[English](./README.md) · **繁體中文**

用一個 iOS 捷徑清理 Facebook、Instagram 和 Threads 的分享網址。捷徑只讀取執行當下的剪貼簿，不會出現在分享選單。

**v1.0.0 已通過 iOS 實機測試。** 三個平台的受測網址都能在清理後寫回剪貼簿並顯示，開啟後也都指向原本的內容。

## 安裝與使用

1. 下載 [CleanShare.shortcut](./CleanShare.shortcut)，在 iPhone 的「檔案」App 開啟並加入捷徑。若已有舊版，選擇取代。
2. 在社群 App 複製一個貼文網址，執行 **CleanShare**。
3. 成功時，捷徑會將清理後的網址寫回剪貼簿並顯示結果。若無法辨識網址，原剪貼簿內容會保留。

| 平台 | 支援的連結範例 | 保留的資訊 |
| --- | --- | --- |
| Facebook | 貼文、社團貼文、照片、Reels、影片 | 貼文與作者 ID、照片 ID、相簿參數 |
| Instagram | 貼文、輪播照片、Reels、個人頁 | 貼文代碼、輪播位置、帳號路徑 |
| Threads | threads.com 和 threads.net 貼文 | 作者和貼文代碼 |

請複製網址。圖片檔本身不一定包含原始貼文連結。目前一次只處理一個網址。

一般網址在裝置上處理。支援的短網址會透過 iOS「展開 URL」連線至平台。移除分享參數無法保證匿名，也不會改變貼文的存取權限。

## 建置與驗證

在 Windows 上安裝 Python 和 [uv](https://docs.astral.sh/uv/)，從專案根目錄執行以下指令。

```powershell
python src/build.py
uv run --no-project --with lzfse==0.4.2.post1 python tests/check.py
```

建置只會產生 `build/CleanShare.unsigned.shortcut`。測試會解開根目錄的已簽署檔，比對動作內容，再使用 Windows ICU 模擬剪貼簿流程。

修改流程後，需另行簽署新版。將簽署結果放在 `build/CleanShare.candidate.shortcut`，以相同測試指令加上 `--candidate` 驗證，通過後再取代根目錄的安裝檔。

更多資訊請看[測試紀錄與限制](docs/verification.md)。原始捷徑、規格書與含實際網址的紀錄只保留在本機 `local/`。
