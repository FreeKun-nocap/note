```
#!/bin/bash

packageName=$1
depends=$(apt-cache depends $1 --recurse --no-recommends --no-suggests --no-conflicts --no-breaks --no-replaces --no-enhances 2 | sed "s/[|]*.*Depends: //" | sed "s/^<//" | sed "s/>$//")

output=$(apt download ${depends} 2>&1)

if [ -z "$output" ];then
    echo "complete!"
    exit 1
else
    errorPackages=$(echo "$output" | grep -oP 'package \K\S+')
    for e in ${errorPackages}; do
      depends=$(echo "${depends}" | sed "s/^${e}$//g")
    done
    set -e
    apt download ${depends}
fi

exit

```

```
# -*- coding: utf-8 -*-
#!/usr/bin/env python3
import subprocess
import logging
import sys
import time
import re

logging.basicConfig(
    format="%(asctime)s - %(levelname)s :  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S ",
    level=logging.DEBUG,
    filename="get_deb_with_dep_recurisve.log",
)
# 创建一个处理器，用于输出日志到控制台
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
# 创建控制台日志的格式
console_formatter = logging.Formatter(
    "%(asctime)s - %(levelname)s :  %(message)s", "%Y-%m-%d %H:%M:%S"
)
console_handler.setFormatter(console_formatter)
# 获取根日志记录器并添加控制台处理器
logging.getLogger().addHandler(console_handler)

DEPENDICES_PACKAGES = set()
TO_SEARCH = set()
SEARCHED = set()


# 调用简单的命令
# 打印命令的标准输出 print(result.stdout)
# 打印命令的标准错误 print(result.stderr)
def run_command(command):
    result = subprocess.run(
        command, capture_output=True, text=True, shell=True, check=False
    )
    return result


def get_dependices_packages(package_name):
    command = f"apt-cache show {package_name} | grep -m 1 'Depends:' | sed 's/Pre-Depends://g' | sed 's/Depends://g' | sed 's/>=[^,]*//g' | sed 's/>>[^,]*//g' | sed 's/<<[^,]*//g' | sed 's/<=[^,]*//g' | sed 's/|[^,]*//g' | sed 's/(//g' | sed 's/)//g' | sed 's/ //g' | sed 's/,/ /g'"
    result = run_command(command)
    if result.returncode != 0:
        logging.error(f"[ERROR] {result.stderr}")
        return set()
    dependices_packages = set(result.stdout.split())
    logging.debug(f"[GET_PACKAGES] {dependices_packages}")
    return dependices_packages


def get_recursive_dependices_packages(package_name):
    DEPENDICES_PACKAGES.add(package_name)
    logging.debug(f"[ADD] {package_name}")
    new_dependices_packages = get_dependices_packages(package_name)
    DEPENDICES_PACKAGES.update(new_dependices_packages)
    logging.debug(f"[ADD] {DEPENDICES_PACKAGES}")
    TO_SEARCH.update(new_dependices_packages)
    logging.debug(f"[READY] {TO_SEARCH}")
    while True:
        package_name = TO_SEARCH.pop()
        if package_name in SEARCHED:
            continue
        SEARCHED.add(package_name)
        logging.debug(f"[TO_DO] {package_name}")
        new_dependices_packages = get_dependices_packages(package_name)
        for package in new_dependices_packages:
            CONTINUE_FLAG = False
            # 判断是否已经存在
            package_no_version = package.split("=")[0]
            for p in DEPENDICES_PACKAGES:
                if package_no_version == p.split("=")[0]:
                    CONTINUE_FLAG = True
                    logging.debug(f"[IGNORE] {package} beacuse {p}")
                    break
            if CONTINUE_FLAG:
                continue
            if package not in SEARCHED:
                TO_SEARCH.add(package)
                logging.debug(f"[TO_DO_ADD] {package}")
            DEPENDICES_PACKAGES.add(package)
            logging.info(f"[ADD_PACKAGE] {package}")
        if len(TO_SEARCH) == 0:
            break
    logging.info(f"[FINSHED] {DEPENDICES_PACKAGES} {len(DEPENDICES_PACKAGES)}")


def test():
    name = "ceph-common"
    get_dependices_packages(name)


def download_packages(packages: set):
    result = run_command(f"apt-get download {' '.join(packages)}")
    if result.returncode != 0:
        remove_packages_1 = re.findall(
            r"E: Can't select candidate version from package (.+) as it has no candidate",
            result.stderr,
        )
        remove_packages_2 = re.findall(
            r"E: Unable to locate package (.+)\n",
            result.stderr,
        )
        logging.debug(f"[REMOVE] {remove_packages_1} {remove_packages_2}")
        for i in remove_packages_1:
            packages.remove(i)
        for i in remove_packages_2:
            packages.remove(i)
        result = run_command(f"apt-get download {' '.join(packages)}")
    logging.info(f"[DOWNLOAD] {' '.join(packages)}")


def main():
    for PACKAGE_NAME in PACKAGE_NAME_LIST:
        get_recursive_dependices_packages(PACKAGE_NAME)
        download_packages(DEPENDICES_PACKAGES)


if __name__ == "__main__":
    START_TIME = int(time.time())
    args = sys.argv
    if len(args) > 1:
        PACKAGE_NAME_LIST = args[1:]
    else:
        print("Input the package name")
    main()
    END_TIME = int(time.time())
    logging.info(f"[Time-consuming] {END_TIME-START_TIME}s")

```