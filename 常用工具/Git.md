# 一、git文件状态
1. Untarcked：文件未加入git仓库
2. Unmodeify: 文件已加入git仓库，未被修改过
3. Modified: 文件已加入git仓库，已被修改过
4. Staged: 文件已经提交到git代码仓库

# 二、常用命令
- 查看本地配置： git config -l
- 修改本地配置名称：git config --global user.name "${name}"
- 修改本地配置邮箱：git config --global user.email "${email}"
- 查看git状态：git status
- 查看历史commit：git log

## 1. 仓库管理
- 初始化本地项目：git init
- 克隆远程仓库到本地：git clone ${url}
- 添加文件到git仓库：git add ${name}
- 提交文件到git仓库：git commit -m ${remark}
- 提交本地仓库到远程仓库：git push
- 回退commit：git reset ${name_hash}

## 2. 分支管理
- 查看分支：git branch  # -r 代表远程
- 新建分支：git branch ${name}
- 新建并切换到一个分支：git checkout -b ${name}
- 删除分支：git branch -d ${name}
    