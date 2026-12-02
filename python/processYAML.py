# Registers the application's API with LWW: uploads the spec, parses it
# with its path prefix and installs every method of every path. The spec's
# file name (api.yaml) and the path prefix (api.pathPrefix, by default
# /<folder.name>/API/v1) are in lwwApp.yaml next to this script; a target in
# runtimeTargets.yaml can overrule them with its own "api:".
#
# python processYAML.py [target] [--list] [--debug]
#   Host and sign-in come from runtimeTargets.yaml (runtimeTarget.py); the
#   spec is read on the host from the target's remoteOASDir.
import json
import lwwApp
import runtimeTarget
import sys

from urllib.parse import quote
from Globals import Globals
from MyRequests import MyRequests

parser = runtimeTarget.argParser("Register the application's API with an LWWAPI server")
args = parser.parse_args()

target = runtimeTarget.useTarget(args, "/LWWAPI/API")

API_YAML, API_PATH_PREFIX = lwwApp.require("api", lwwApp.load(target)["api"], "yaml", "pathPrefix")

if not target.get("remoteOASDir"):
    sys.exit(f"Target '{target['name']}' has no remoteOASDir")

print(f"Registering {API_YAML} on {target['name']} ({target['host']})")

runtimeTarget.signIn(target)

def failure(what, resp):
    """Stop with what failed and LWW's answer."""
    sys.exit(f"FAILED {what}: {resp.status_code} {resp.text.strip()}")

def withId(value):
    """pathWithId as LWW returns it (Y/N, or a boolean) -> True/False."""
    if isinstance(value, str):
        return value.strip().upper() in ("Y", "YES", "TRUE", "1")
    return bool(value)

def getAPIPaths(idAPI):
    # LWW returns at most 20 paths per call; APIPath_start asks for the next page
    myPaths = []
    seenIDs = set()
    uri = f"{Globals.pathPrefix}/APIPath?ID_API={idAPI}"

    while True:
        respget = MyRequests.get(uri)

        # A 404 on a later page means there are no more paths
        if (respget.status_code == 404 and myPaths):
            break

        if (respget.status_code != 200):
            failure("listing the paths", respget)

        page = json.loads(respget.text).get('APIPath', [])
        # The spec doesn't say whether APIPath_start is inclusive, so skip paths already seen
        newPaths = [p for p in page if p['ID_APIPath'] not in seenIDs]

        if not newPaths:
            break

        myPaths.extend(newPaths)
        seenIDs.update(p['ID_APIPath'] for p in newPaths)

        if (len(page) < 20):
            break

        uri = f"{Globals.pathPrefix}/APIPath?ID_API={idAPI}&APIPath_start={quote(page[-1]['APIPath'], safe='/')}"

    return myPaths

def doStuff():
    yamlName = f"{target['remoteOASDir'].rstrip('/')}/{API_YAML}"
    resppost = MyRequests.post(f"{Globals.pathPrefix}/APIYAML", {'YAMLName': yamlName})
    if (resppost.status_code not in (200, 201)):
        failure(f"uploading {yamlName}", resppost)
    myYAML = json.loads(resppost.text)
    print(f"Uploaded {yamlName}")

    resppost = MyRequests.post(f"{Globals.pathPrefix}/APIYAMLParse",
                               {'ID_APIYAML': myYAML['ID_APIYAML'],
                                'APIPathPrefix': API_PATH_PREFIX})
    if (resppost.status_code != 200):
        failure(f"parsing {API_YAML}", resppost)

    myPaths = getAPIPaths(myYAML['ID_API'])
    print(f"Parsed with prefix {API_PATH_PREFIX}: {len(myPaths)} paths\n")

    # Install every method; a failure is reported with LWW's answer and the
    # rest still goes on
    installed, failed = 0, []
    for APIPath in myPaths:
        respget = MyRequests.get(f"{Globals.pathPrefix}/APIMethod?ID_APIPath={APIPath['ID_APIPath']}")

        if (respget.status_code == 404):
            continue                   # a path without methods
        if (respget.status_code != 200):
            print(f"  FAILED       {APIPath['APIPath']}: listing its methods")
            print(f"               {respget.status_code} {respget.text.strip()}")
            failed.append(f"{APIPath['APIPath']} (methods)")
            continue

        for APIMethod in json.loads(respget.text)['APIMethod']:
            method = APIMethod['APIMethod']
            # LWW keeps a path and its .../{id} variant as one path; the
            # method says which of the two it is
            idText = "with ID   " if withId(APIMethod['pathWithId']) else "without ID"
            resppost = MyRequests.post(f"{Globals.pathPrefix}/APIIST",
                                       {'ID_API': myYAML['ID_API'],
                                        'APIPath': APIPath['APIPath'],
                                        'APIMethod': method,
                                        'pathWithId': APIMethod['pathWithId']})
            if (resppost.status_code == 200):
                print(f"  OK     {method.upper():6} {idText} {APIPath['APIPath']}")
                installed += 1
            else:
                print(f"  FAILED {method.upper():6} {idText} {APIPath['APIPath']}")
                print(f"               {resppost.status_code} {resppost.text.strip()}")
                failed.append(f"{method.upper()} {idText.strip()} {APIPath['APIPath']}")

    print(f"\n{installed} methods installed, {len(failed)} failed")
    if failed:
        sys.exit(1)

doStuff()
