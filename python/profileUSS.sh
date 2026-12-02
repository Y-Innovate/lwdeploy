#!/bin/sh
# Renders one DDL or JCL member with the values of an environment and
# writes it, converted to EBCDIC 037, to an output file (DEPLOY.zmake):
#   profileUSS.sh <template dir> <template name> <env file> <output file>
# Exits 8 if rendering or converting fails, with the error on stderr, so
# the deploy stops instead of uploading an empty member. (In a pipe, only
# the return code of the last command counted.)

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

rendered="$4.render"
rm -f "$rendered" "$4"

python python/profileUSS.py "$1" "$2" "$3" > "$rendered"
rc=$?
if [ $rc -ne 0 ]; then
  echo "profileUSS.sh: rendering $1/$2 failed (rc=$rc)" >&2
  rm -f "$rendered"
  exit 8
fi

iconv -f 1047 -t 037 -T < "$rendered" > "$4"
rc=$?
rm -f "$rendered"
if [ $rc -ne 0 ]; then
  echo "profileUSS.sh: iconv of $2 failed (rc=$rc)" >&2
  rm -f "$4"
  exit 8
fi

exit 0
