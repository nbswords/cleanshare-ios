# 測試紀錄與限制

2026-12-15 驗證的剪貼簿版包含 51 個動作。第一個動作讀取剪貼簿，全流程只有一個寫入剪貼簿的動作。

## v1.0.1 提示文字更新

比對兩版已簽署的捷徑，只有 FB01 的提示文字改為使用任一瀏覽器。Windows 自動測試全部通過，此版未另做 iOS 實機測試。

安裝檔 SHA-256 為 `21083B03D8C68A3F119F64E067ED5FB2E01D4BD58AFEDAFD248810DF05209AF4`。

## v1.0.0 的 iOS 實機測試

安裝檔 SHA-256 為 `17FCA8AA75E93A6AB4311C60FC754818CF68064EFF74A6E57806FF419BF11B38`。

使用者確認在 iOS 裝置上執行捷徑後，Facebook、Instagram 和 Threads 的受測連結都成功清理。捷徑會將結果寫回剪貼簿並顯示網址，開啟後都能看到原本的內容。

實機測試未記錄 iOS 版本、樣本數或個別連結類型。下列七個連結的驗證另在 Windows 上進行。

## Windows 測試涵蓋範圍

- Windows 測試通過 822 個合成案例，共 1,519 次模擬執行。涵蓋欄位順序、重複 ID、輪播位置、無效轉址、失敗時保留剪貼簿，以及重複清理。
- 七個真實分享網址包含 Facebook 貼文兩則與 Reel 一則、Threads 貼文兩則、Instagram 貼文與 Reel 各一則。使用 HEAD 和 GET 觀察轉址，將結果交給模擬器，再比對清理前後頁面的 canonical URL，七組皆相符。
- 真實網址與分享代碼未納入版本控制。若要重跑連線測試，先依 README 建置，再將測試資料存於本機 `local/cases.txt`。每行依序填入原始網址和預期結果，以空格隔開。

```powershell
Get-Content local/cases.txt | uv run --no-project --with lzfse==0.4.2.post1 python tests/live_check.py
```

## 已知限制

尚未驗證收件人是否能辨識分享者。Instagram 的四字母參數依名稱與值的格式判斷，未來可能誤刪相似欄位。短網址的中途轉址由 iOS 控制，捷徑只檢查展開後的目的地。

若出現 FB01，代表短網址沒有展開。若出現 FB02，代表無法辨識目的地。請用瀏覽器開啟原始貼文，複製網址後再啟動 CleanShare。
