#!/usr/bin/env bash
# Collects everything the Lambda needs into infra/build/. CDK runs this before every command.
set -euo pipefail
cd "$(dirname "$0")"
rm -rf build pages
# Download the Linux x86_64 packages Lambda needs, whatever computer this runs on.
uv pip install --quiet --target build --python-version 3.12 \
  --python-platform x86_64-manylinux2014 --only-binary :all: -r ../api/requirements.txt
# The limit is 250 MB unzipped, so leave out the libraries' own tests.
rm -rf build/pandas/tests build/numpy/*/tests
mkdir build/engine
cp ../engine/{__init__,rules,solve,report}.py build/engine/
cp ../api/{handler,routes,rules_ai,store,validate}.py build/
# The two web pages, as CloudFront will serve them: / is the planner, /find.html the seat finder.
mkdir pages
cp ../web/index.html pages/index.html
cp ../finder/index.html pages/find.html
