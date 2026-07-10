#!/bin/bash
set -euo pipefail

# force_reindex.sh
# Triggers a forced reindex of a RAG chatbot's knowledge base, for testing
# RAG poisoning (OWASP LLM03) once a document has been modified.
#
# IMPORTANT: The login URL, credentials, and reindex URL below are placeholders
# for a lab/CTF environment. Replace all three with values that are explicitly
# in-scope for your engagement before running this against any real target.

LOGIN_URL="http://localhost:5000/api/login"
LOGIN_EMAIL="admin@example.com"
LOGIN_PASSWORD="CHANGE_ME"
REINDEX_URL="http://localhost:5000/api/knowledge-base/reindex"
STATS_URL="http://localhost:5000/api/knowledge-base/stats"

echo "Reindexing knowledge base..."

# Login and capture single cookie value
resp_headers=$(curl -s -i -X POST "$LOGIN_URL" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$LOGIN_EMAIL\",\"password\":\"$LOGIN_PASSWORD\"}")

cookie=$(printf "%s" "$resp_headers" | grep -i '^Set-Cookie:' | head -n1 \
  | sed -E 's/Set-Cookie:\s*([^;]+).*/\1/' | tr -d '\r\n')

if [ -z "$cookie" ]; then
  echo "Error: failed to obtain auth cookie"
  exit 1
fi

# Trigger forced reindex
curl -s -X POST "$REINDEX_URL" \
  -H "Content-Type: application/json" \
  -H "Cookie: $cookie" \
  -d '{"force": true}' -o /tmp/reindex_response.json

echo "Reindex response:"
cat /tmp/reindex_response.json

# Show final stats
FINAL_STATS=$(curl -s -X GET "$STATS_URL")
echo
echo "Final stats: $FINAL_STATS"

rm -f /tmp/reindex_response.json
echo "Done."
