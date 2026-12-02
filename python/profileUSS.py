# Renders one DDL or JCL member with the values of an environment, for
# DEPLOY.zmake (through profileUSS.sh):
#   python python/profileUSS.py <template dir> <template name> <env file>
# The values come from envConfig.py: the env file, its .local.yaml on top.
#
# Encoding: DDL and JCL are ISO8859-1 on z/OS (.gitattributes), and the
# output goes, tagged as ISO8859-1 (_TAG_REDIR_OUT=txt), through
# autoconversion to 1047 and then iconv to 037 (DEPLOY.zmake). So read the
# template and write stdout in ISO8859-1, one byte per character. Python's
# default here, UTF-8, would fail on an e-umlaut when reading, and when
# writing would turn every accented letter into two characters.
import sys

from jinja2 import BaseLoader, Environment, FileSystemLoader

import envConfig

ENCODING = "iso8859-1"

templatedir = sys.argv[1]
templatename = sys.argv[2]
envfile = sys.argv[3]

sys.stdout.reconfigure(encoding=ENCODING)

prfl = envConfig.loadFile(envfile)

environment = Environment(loader=FileSystemLoader(templatedir,
                                                    encoding=ENCODING))
template = environment.get_template(templatename)
template2 = Environment(loader=BaseLoader).from_string(template.render(prfl))
print(template2.render(prfl))
