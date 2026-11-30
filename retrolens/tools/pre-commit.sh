#!/bin/sh
# 提交前先自检：单测 + 复盘自审。装法：
#   cp tools/pre-commit.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
set -e
python -m unittest discover -s tests -t . > /dev/null
if [ -f docs/AAR.md ]; then
  python -m retrolens.cli check . --aar docs/AAR.md --fail-on-conflict
fi
