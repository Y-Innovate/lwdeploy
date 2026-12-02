#!/bin/sh
# Renders one DDL or JCL member with the values of an environment and
# writes it in ISO8859-1 to an output file (DEPLOY.zmake):
#   profileUSS.sh <template dir> <template name> <env file> <output file>
# Exits 8 if rendering or tagging fails, with the error on stderr, so
# the deploy stops instead of uploading an empty member.

PYZ=/usr/lpp/IBM/cyp/v3r13/pyz

export PATH=$PYZ/bin:$PATH
export LIBPATH=$PYZ/lib:$LIBPATH

export _BPXK_AUTOCVT='ON'
export _CEE_RUNOPTS='FILETAG(AUTOCVT,AUTOTAG) POSIX(ON)'
export _TAG_REDIR_ERR=txt
export _TAG_REDIR_IN=txt
export _TAG_REDIR_OUT=txt

export _BPX_SHAREAS=YES
export _BPX_SPAWN_SCRIPT=YES

if [ $# -ne 4 ]; then
  echo "usage: profileUSS.sh <template dir> <template name> <env file> <output file>" >&2
  exit 8
fi

thisdir=$(dirname $0)

cd $thisdir
cd ..

# The Python venv with jinja2 and PyYAML: $LWD_VENV, or else ~/venv
. "${LWD_VENV:-$HOME/venv}/bin/activate"

# An empty file with the tag of the files git checks out, set before
# writing: a tag left by an earlier run could make z/OS convert the output
true > "$4" && chtag -tc ISO8859-1 "$4"
rc=$?
if [ $rc -ne 0 ]; then
  echo "profileUSS.sh: creating or tagging $4 failed (rc=$rc)" >&2
  exit 8
fi

python python/profileUSS.py "$1" "$2" "$3" "$4"
rc=$?
if [ $rc -ne 0 ]; then
  echo "profileUSS.sh: rendering $1/$2 failed (rc=$rc)" >&2
  exit 8
fi

exit 0
