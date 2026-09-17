## 1. spec文件
spec 是 rpm 的配置文件，包括：软件基础信息，以及安装、卸载前后执行的脚本，对源码包解压、打补丁、编译，安装路径和文件引用等,其中需要注意的地方为：虚拟路径的位置，以及宏的定义。

## 2. 参数
必选：
1. Name、Version：名称、版本号
2. Release: 发布序列号，标明第几次打包
3. License：版权
4. Summary：简述软件包的内容

可选：
1. Source0：该软件的源代码所在的位置
2. Group: 软件分组，建议使用：Applications/System
3. BuildRoot：安装或编译时使用的临时目录，默认值：%{name}-%{version}-%{release}.x86_64

## 3. 步骤
- %prep： 用于创建构建环境
- %build： 用于编译源码
- %install： 用于整理虚拟目录到真实目录的映射
- %files： 将文件放置在真实目录的指定位置
- %clean： 用于清理build过程中产生的文件和目录
- %description: 软件的详细说明
- %defattr: 定义 rpm 包安装时创建的相关目录及文件的权限，例如%defattr (-,root,root)，代表(mode,owner,group)，-表示默认值，对文本文件是0644，可执行文件是0755
