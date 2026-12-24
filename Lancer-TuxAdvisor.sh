#!/bin/sh
set -eu
cd "$(dirname "$0")"
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3,10))' 2>/dev/null; then
    echo "Python 3.10+ requis / Python 3.10+ required"
    exit 1
fi
exec python3 -B -m tuxadvisor "$@"
