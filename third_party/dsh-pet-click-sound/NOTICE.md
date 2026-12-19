# DSHpet 点击音效

- 项目：https://github.com/PC2005-cloud/dsh-pet （v0.4.14）
- 作者：PC2005-cloud
- 许可：MIT，许可证全文见同目录 `LICENSE-MIT`。
- 本项目使用的文件：`assets/sound/click-duck.wav`（原样复制为 `frontend/public/sounds/click-duck.wav`，未修改）。
- 使用位置：点击首页或右下角的鲸鱼娘大肥鱼时播放；音量 0.5，100ms 内连续点击只响一次，播放失败静默。
- 实现参考：`dsh-pet/src/client/pet/click-sound.ts`；设置页的「点击音效」开关状态保存在浏览器 localStorage（`zhixue_click_sound`）。
