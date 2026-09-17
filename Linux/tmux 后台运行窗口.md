# 一、安装
    yum install tmux

# 二、常用命令
## (1) 命令行操作
- 新建名为$name的窗口：tmux new -s $name
- 查看窗口列表：tmux ls
- 连接上一个窗口：tmux a
- 连接指定窗口：tmux a -t $name
- 关闭上一个窗口：tmux kill-session
- 关闭指定窗口：tmux kill-session -t $name
## (2) 窗口内操作
- 退出窗口：ctrl+b d
- 查看窗口列表：ctrl+b s
- 关闭窗口：ctrl+b &
- 垂直分屏：ctrl+b %
- 水平分屏：ctrl+b "
- 切换分屏窗口：ctrl+b ↑|↓|←|→
- 最大化当前窗口：ctrl+b z &nbsp;&nbsp;&nbsp;&nbsp; (再按一次恢复)
- 关闭当前窗口：ctrl+b x
- 查看历史输出：ctrl+b ↑|↓
- 窗口同步：ctrl+b :set synchronize-panes