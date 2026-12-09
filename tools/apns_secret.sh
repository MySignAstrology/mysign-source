#!/usr/bin/env bash
# Put the Apple push key into a stack's secret, without it ever being printed.
#
#   tools/apns_secret.sh ~/Downloads/AuthKey_ABC123DEFG.p8 ABC123DEFG [mysign|mysign-staging]
#
# Adds apns_key (the .p8 text), apns_key_id, apns_team_id and apns="1" to the
# stack's secret and keeps every other key as it is. Staging also gets
# apns_env="sandbox" (Xcode-run builds); production must not have it.
# The functions read secrets at cold start: deploy afterwards (docs/ios-push.md).
set -euo pipefail
P8=${1:?path to the .p8 file}; KEY_ID=${2:?the key ID Apple shows next to the key}; STACK=${3:-mysign}
TEAM_ID=P6KRCT46JL
case "$STACK" in mysign|mysign-staging) ;; *) echo "stack must be mysign or mysign-staging" >&2; exit 2;; esac
[[ "$KEY_ID" =~ ^[A-Z0-9]{10}$ ]] || { echo "the key ID is 10 letters and digits" >&2; exit 2; }
grep -q "BEGIN PRIVATE KEY" "$P8" || { echo "that file isn't a .p8 key" >&2; exit 2; }
export AWS_PROFILE=${AWS_PROFILE:-mysign} AWS_REGION=${AWS_REGION:-us-east-2}
ARN=$(aws cloudformation describe-stacks --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='SecretArn'].OutputValue" --output text)
[ -n "$ARN" ] && [ "$ARN" != "None" ] || { echo "couldn't find the $STACK secret" >&2; exit 1; }
# Read first, into a private temp file: if the read fails, nothing is written.
umask 077
CUR=$(mktemp); trap 'rm -f "$CUR"' EXIT
aws secretsmanager get-secret-value --secret-id "$ARN" --query SecretString --output text > "$CUR"
P8="$P8" KEY_ID="$KEY_ID" TEAM_ID="$TEAM_ID" STACK="$STACK" CUR="$CUR" python3 -c '
import json, os, sys
cur = json.load(open(os.environ["CUR"]))
if not cur.get("session_secret"):
    sys.exit("the secret looks wrong (no session_secret); nothing was changed")
cur.update(apns="1", apns_key=open(os.environ["P8"]).read().strip(),
           apns_key_id=os.environ["KEY_ID"], apns_team_id=os.environ["TEAM_ID"])
if os.environ["STACK"] == "mysign-staging":
    cur["apns_env"] = "sandbox"
else:
    cur.pop("apns_env", None)
json.dump(cur, open(os.environ["CUR"], "w"))'
aws secretsmanager put-secret-value --secret-id "$ARN" --secret-string "file://$CUR" \
  --query VersionId --output text >/dev/null
echo "Saved the push key to the $STACK secret (apns, apns_key, apns_key_id, apns_team_id). Now deploy $STACK."
