#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
rm -rf build pages
uv pip install --quiet --target build --python-version 3.12 \
  --python-platform x86_64-manylinux2014 --only-binary :all: -r ../api/requirements.txt
rm -rf build/pandas/tests build/numpy/*/tests
mkdir -p build/engine build/site
cp ../engine/{__init__,rules,solve,report}.py build/engine/
cp ../api/{handler,routes,rules_ai,store,validate}.py build/
cp ../web/index.html build/site/index.html
cp ../finder/index.html build/site/find.html
mkdir -p pages
cp ../web/index.html pages/index.html
cp ../finder/index.html pages/find.html
echo "Lambda package and local page preview prepared."
du -sh build