[English](README.md) | **繁體中文**

# baodr-quota-bar

![額度列](mods/quota-bar/preview.zh-TW.png)

在 [Herdr](https://herdr.dev) 底部隨時顯示 **Claude Code、Codex、Antigravity（反重力）** 的剩餘額度和重置時間。

## 安裝

把這段貼給你在 Herdr 裡的 agent（Claude Code、Codex 都可以）：

```
安裝這個 Herdr mod：https://github.com/gino2013/baodr-quota-bar（mods/quota-bar）。
先讀 RECIPE.md 和程式碼，如果我有用 Claude Code，幫我設定 statusline。
```

或手動安裝：

```sh
git clone https://github.com/gino2013/baodr-quota-bar
cp -R baodr-quota-bar/mods/quota-bar ~/.config/herdr-app/mods/
```

用 Claude Code 還要多一步（額度列的數字來自 status line）：在 `~/.claude/settings.json` 最外層加：

```json
"statusLine": { "type": "command", "command": "tee \"${CLAUDE_CONFIG_DIR:-$HOME/.claude}/statusline_input.json\" >/dev/null" }
```

已經有 `statusLine` 就不要蓋掉：把 `tee` 接在你原本的指令前面（`your-statusline-command` 換成你的指令，`\"` 跳脫要保留）：

```json
"statusLine": { "type": "command", "command": "tee \"${CLAUDE_CONFIG_DIR:-$HOME/.claude}/statusline_input.json\" | your-statusline-command" }
```

然後重開 Claude Code，等它回答一次後才有數字。還是顯示「還沒有資料」？執行 `grep -c rate_limits ~/.claude/statusline_input.json`：沒有這個檔案代表設定沒生效；`0` 代表還沒回答過，或帳號沒有 5 小時／每週額度（API 金鑰、按用量計費）。

需要 `python3`。沒裝的工具不會顯示。目前只在 macOS 測過。

## 使用

![demo](mods/quota-bar/demo.gif)

- 顏色看剩餘百分比：綠 ≥70%、黃 40–69%、橘 15–39%、紅 <15%。
- 點任一個工具，看用得太快還是很充裕、照這速度何時用完。
- ⚠ 代表這個週期撐不到重置就會用完。
- 右邊的 `中`／`EN` 按鈕切換語言。

**小頭像：** 底部的「Icon」按鈕可顯示／隱藏。點某個工具打開彈窗，「換成我的圖」可選自己的圖檔（只存在本機），「還原頭像」換回預設。內附的三張頭像版權所有，不包含在 MIT 授權內。

換主題和背景：[baodr-theme-switcher](https://github.com/gino2013/baodr-theme-switcher)

**誰用掉最多：** 點 Claude、Codex 或 Antigravity，可看目前週期（該工具最短的那個）用最多的對話，最多五個：名稱、最後執行時間、你最近交代的事、token 用量和估算占比；標題下方是這個週期已用的 token 和推估總量（含快取；已用 token ÷ 已用 %，剛開始用時誤差大，別台電腦或網頁版的用量也會讓它偏低）。底下那一列另外顯示你最近那個 Claude 對話用掉多少。全部只在本機讀取：`~/.claude/projects`、`~/.codex`、`~/.gemini`。如果用 `sudo` 執行 Claude Code，App 讀不到這些紀錄；macOS 可以這樣給自己的帳號讀取權限：

```sh
sudo find ~/.claude/projects -type d -exec chmod +a "user:$USER allow list,search,readattr,readextattr,readsecurity,file_inherit,directory_inherit" {} +
sudo find ~/.claude/projects -type f -exec chmod +a "user:$USER allow read,readattr,readextattr,readsecurity" {} +
```

點進哪個終端機，就立刻查那個帳號的數字；視窗看得到時每 3 秒再查一次。對話排行和 Antigravity 更新得比較慢。Claude 回覆月額度已用完時，不管估算剩多少，都直接顯示 0%。

## 切換 Claude 帳號(或按用量計費的公司帳號)

用量列要知道現在登入的是哪個帳號,不然切帳號後會一直顯示舊帳號的數字。Herdr 常常讀不到 `~/.claude.json`(只有執行 Claude Code 的使用者能讀),所以讓 Claude Code 的 statusline 把 email 寫到 Herdr 讀得到的檔案。在 `~/.claude/settings.json` 的 `statusLine` 指令裡,`tee` 前面加上:

```sh
d=${CLAUDE_CONFIG_DIR:-$HOME/.claude}; jq -r '.oauthAccount.emailAddress // empty' \"${CLAUDE_CONFIG_DIR:-$HOME}/.claude.json\" > \"$d/statusline_acct\"; tee \"$d/statusline_input.json\"
```

用量列也從 `~/.claude/statusline_input.json` 讀 5h／週額度,所以 `tee` 一定要寫這個檔(如果你有自己的 statusline 指令,接在後面用 `| 你的指令`)。

同時開好幾個帳號(`CLAUDE_CONFIG_DIR=~/.claude2 claude`,資料夾名稱要是 `~/.claude*`):用量列顯示你所在終端機的帳號,切過去就立刻換。

按用量計費的帳號(公司帳號,沒有 5h／週額度)會顯示「月 N%」,代表每月預算還剩多少。建立 `~/.config/herdr-quota-bar.json`,例如 `{"spend_accounts": ["me@company.com"], "spend_cap_usd": 100, "spend_already_used_usd": 0}`:`spend_accounts` 裡的帳號(信箱就是 `~/.claude.json` 裡的那個)固定顯示月預算,`spend_cap_usd` 是預算,`spend_already_used_usd` 是後台已顯示的金額。花費由 [ccusage](https://github.com/ryoppippi/ccusage) 算(請先 `npm i -g ccusage`),它分不出帳號,所以只算每月第一次執行後新增的花費,起點是 `spend_already_used_usd`(後台已顯示的金額)。每 5 分鐘用最低優先權重算一次。

## 分頁依帳號標色（選用）

![分頁顏色](extras/tab-colors.png)

[extras/tab-colors.py](extras/tab-colors.py) 會替 Herdr 分頁列的名稱上色：同一個 Claude 帳號（`~/.claude`、`~/.claude2`…）同一個顏色，Codex 和 Antigravity 各一色。名稱底下是一道刷筆痕，結尾是 `_Op` 或 `_Son` 的幫手分頁顏色比較暗。左下角的小字母是目前模型的第一個字母（O = Opus、S = Sonnet、H = Haiku、F = Fable、M = Mythos），回答過一次才會出現。主要的 Claude 分頁（不是幫手的）圖示旁會有三顆金色星星。點到的分頁整格變白。需要同時使用 quota-bar，由它提供每個終端機的帳號。

```sh
python3 extras/tab-colors.py   # in this repo's folder
```

Herdr 的兩種分頁列(`sheet-tabs`、`tabs`)都支援。更新 Herdr 後顏色不見了,再執行一次即可。還原:`python3 extras/tab-colors.py --off`。

## 清理提醒(選用)

對話越長越耗用量,因為每次都要把整段對話重送一遍。[extras/clear-reminder.py](extras/clear-reminder.py) 會提醒你什麼時候該重新開始。任何終端機都能用,不一定要有 Herdr。

```bash
python3 extras/clear-reminder.py   # in this repo's folder
```

- Claude Code 的對話壓縮滿兩次,狀態列會出現紅字提醒。Claude 會做完手上這一步、存好進度,然後停下來。
- 輸入 `/clear`,再輸入 `/c`,新對話會從停下的地方接著做。
- 要去睡覺時輸入 `/night`(守夜模式),Claude 會自己做下去不停;需要你決定的事留到早上。`/night off` 結束,忘了關的話 12 小時後自動結束。

所有帳號資料夾(`~/.claude`、`~/.claude2`…)一次裝好,保留你原本的狀態列,並先備份 `settings.json`。還原:`python3 extras/clear-reminder.py --off`。支援 macOS 和 Linux。提醒文字是英文。

## 對話依帳號分開、可選排序

「誰用掉最多」只列目前登入的 Claude 帳號的對話(紀錄檔裡有 `accountUuid`,沒有的舊紀錄分不出是誰的,不列入)。月預算也是同樣算法,只把這個帳號的紀錄交給 `ccusage`。彈窗上有按鈕,可在「依用量」和「依時間」排序之間切換。預設列 5 筆,按「更多」展開到 10、20,最多 30 筆;列表可用滾輪或 ▲／▼ 按鈕捲動。
