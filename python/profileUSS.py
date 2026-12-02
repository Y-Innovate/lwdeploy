# Renders one DDL or JCL member with the values of an environment, for
# DEPLOY.zmake (through profileUSS.sh):
#   python python/profileUSS.py <template dir> <template name> <env file>
#     <output file>
# The values come from envConfig.py: the env file, its .local.yaml on top.
#
# Encoding: DDL and JCL are ISO8859-1 on z/OS (.gitattributes), and so is
# the output file: one byte per character, written as bytes, so that no
# redirection or iconv can convert it. DEPLOY.zmake uploads it with OGETU
# ISO88591, like the sources in BUILD.zmake. A character outside ISO8859-1
# is an error.
import sys

from jinja2 import BaseLoader, Environment, FileSystemLoader

import envConfig

ENCODING = "iso8859-1"

templatedir = sys.argv[1]
templatename = sys.argv[2]
envfile = sys.argv[3]
outputfile = sys.argv[4]

prfl = envConfig.loadFile(envfile)

environment = Environment(loader=FileSystemLoader(templatedir,
                                                    encoding=ENCODING))
template = environment.get_template(templatename)
template2 = Environment(loader=BaseLoader).from_string(template.render(prfl))
output = (template2.render(prfl) + "\n").encode(ENCODING)

with open(outputfile, "wb") as f:
    f.write(output)
