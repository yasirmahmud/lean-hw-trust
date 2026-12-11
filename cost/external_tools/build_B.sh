#!/bin/bash
set -u
cd "${LHW_ROOT:-.}"
build() {
 local n="$1"; shift
 (cd "tools/src/$n" && "$@") >"tools/logs/$n-build.log" 2>&1
 local rc=$?
 echo "$n $rc" >> tools/logs/build-results.txt
 return "$rc"
}
build cadical bash -c './configure && make -j8' && ln -sf ../src/cadical/build/cadical tools/bin/cadical
build kissat bash -c './configure && make -j8' && ln -sf ../src/kissat/build/kissat tools/bin/kissat
build amulet2 bash -c './configure.sh --cadical=../cadical && make -j8' && ln -sf ../src/amulet2/amulet tools/bin/amulet2
build pacheck bash -c './configure.sh && make -j8' && ln -sf ../src/pacheck/pacheck tools/bin/pacheck
build pacheck2 bash -c 'CC=/opt/rh/gcc-toolset-12/root/usr/bin/g++ ./configure.sh && make -j8' && ln -sf ../src/pacheck2/pacheck tools/bin/pacheck2
build cake_lpr bash -c 'sha256sum -c cake_lpr.sha256 && make -j8' && ln -sf ../src/cake_lpr/cake_lpr tools/bin/cake_lpr
build drat-trim make -j8 && { ln -sf ../src/drat-trim/drat-trim tools/bin/drat-trim; ln -sf ../src/drat-trim/lrat-check tools/bin/lrat-check; }
