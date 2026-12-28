[English](README.md) | **繁體中文**

# herdr-quota-bar

![額度列](mods/quota-bar/preview.zh-TW.png)

在 [Herdr](https://herdr.dev) 底部隨時顯示 **Claude Code、Codex、Antigravity（反重力）** 的剩餘額度和重置時間。

## 安裝

把這段貼給你在 Herdr 裡的 agent（Claude Code、Codex 都可以）：

```
安裝這個 Herdr mod：https://github.com/gino2013/herdr-quota-bar（mods/quota-bar）。
先讀 RECIPE.md 和程式碼，如果我有用 Claude Code，幫我設定 statusline。
```

或手動安裝：

```sh
git clone https://github.com/gino2013/herdr-quota-bar
cp -R herdr-quota-bar/mods/quota-bar ~/.config/herdr-app/mods/
```

需要 `python3`；Claude 要多一行 statusline 設定（見 [RECIPE.md](mods/quota-bar/RECIPE.md)）。
沒裝的工具不會顯示。目前只在 macOS 測過。

## 使用

![demo](mods/quota-bar/demo.gif)

- 顏色看剩餘百分比：綠 ≥70%、黃 40–69%、橘 15–39%、紅 <15%。
- 點任一個工具，看用得太快還是很充裕、照這速度何時用完。
- ⚠ 代表這個週期撐不到重置就會用完。
- 右邊的 `中`／`EN` 按鈕切換語言。

**小頭像：** 底部的「頭像」按鈕可顯示／隱藏。點某個工具打開彈窗，「換成我的圖」可選自己的圖檔（只存在本機），「還原頭像」換回預設。內附的三張頭像版權所有，不包含在 MIT 授權內。

換主題和背景：[herdr-themes](https://github.com/gino2013/herdr-themes)

**誰用掉最多：** 點 Claude、Codex 或 Antigravity，可看目前週期（該工具最短的那個）用最多的對話，最多五個：名稱、最後執行時間、你最近交代的事和估算占比。底下那一列另外顯示你最近那個 Claude 對話用掉多少。全部只在本機讀取：`~/.claude/projects`、`~/.codex`、`~/.gemini`。如果用 `sudo` 執行 Claude Code，App 讀不到這些紀錄；macOS 可以這樣給自己的帳號讀取權限：

```sh
sudo find ~/.claude/projects -type d -exec chmod +a "user:$USER allow list,search,readattr,readextattr,readsecurity,file_inherit,directory_inherit" {} +
sudo find ~/.claude/projects -type f -exec chmod +a "user:$USER allow read,readattr,readextattr,readsecurity" {} +
```
