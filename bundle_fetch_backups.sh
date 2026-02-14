#!/usr/bin/env bash

# Fetch n8n and OpenSearch backup archives into the local bundle directory.
# This is intended to be run from the n8n repo root:
#   cd ~/SWP-News-Summary/n8n
#   ./bundle_fetch_backups.sh
#
# NOTE: Filenames are aligned with bundle_data_setup.sh expectations:
#   - bundle/n8n-data.tar.gz
#   - bundle/opensearch-data.tar.gz
# On download failure (e.g. HTML instead of file) the script does not exit;
# it continues and prints a manual download guide at the end.

mkdir -p bundle

FETCH_FAILED=0

download_from_gdrive () {
  FILE_ID="$1"
  OUTPUT="$2"

  if [ -f "$OUTPUT" ]; then
    echo "✔ $OUTPUT already exists — skipping download"
    return 0
  fi

  echo "⬇ Downloading $OUTPUT from Google Drive..."

  TMP_PAGE=$(mktemp)
  TMP_COOKIE=$(mktemp)

  # First request (may include confirm token)
  curl -s -L -c "$TMP_COOKIE" \
    "https://drive.google.com/uc?export=download&id=${FILE_ID}" \
    -o "$TMP_PAGE"

  CONFIRM=$(grep -o 'confirm=[^&]*' "$TMP_PAGE" | head -n1 | cut -d= -f2)

  if [ -n "$CONFIRM" ]; then
    curl -L -b "$TMP_COOKIE" \
      "https://drive.google.com/uc?export=download&confirm=${CONFIRM}&id=${FILE_ID}" \
      -o "$OUTPUT"
  else
    # If no confirm token, file was small and already downloaded
    mv "$TMP_PAGE" "$OUTPUT"
  fi

  rm -f "$TMP_PAGE" "$TMP_COOKIE"

  # Verify file is not HTML
  if file "$OUTPUT" | grep -q "HTML"; then
    echo "❌ Download failed — got HTML instead of file. Removing invalid file."
    rm -f "$OUTPUT"
    FETCH_FAILED=1
    return 1
  fi

  echo "✔ Downloaded $OUTPUT"
  return 0
}

# -----------------------------------------
# Download n8n backup (to bundle/n8n-data.tar.gz)
# -----------------------------------------
download_from_gdrive \
  "1VVVi7rvpqzDWAkHmybXmMJM2lRjhlaJd" \
  "bundle/n8n-data.tar.gz" || true

# -----------------------------------------
# Download OpenSearch backup (to bundle/opensearch-data.tar.gz)
# -----------------------------------------
download_from_gdrive \
  "15jpeU-q4TmAT6QJkGxd75uNrp9vktkim" \
  "bundle/opensearch-data.tar.gz" || true

if [ "$FETCH_FAILED" -eq 1 ]; then
  echo ""
  echo "⚠ Some downloads failed. You can add the bundle files manually:"
  echo "  1. Place the following files inside the 'bundle' folder (same directory as this script):"
  echo "     - n8n-data.tar.gz"
  echo "     - opensearch-data.tar.gz"
  echo "  2. Get them from your team or the shared Google Drive and copy into: $(pwd)/bundle/"
  echo "  3. Re-run bundle_data_setup to continue with restore and container startup."
  echo ""
else
  echo "✅ All bundle files ready."
fi
exit 0

