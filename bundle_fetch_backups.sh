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
# Download n8n backup (to bundle/n8n-data.tar.gz) — Drive id 15jpeU... = n8n-data.tar.gz
# -----------------------------------------
download_from_gdrive \
  "15jpeU-q4TmAT6QJkGxd75uNrp9vktkim" \
  "bundle/n8n-data.tar.gz" || true

# -----------------------------------------
# Download OpenSearch backup (to bundle/opensearch-data.tar.gz) — Drive id 1VVVi7... = opensearch-data.tar.gz
# -----------------------------------------
download_from_gdrive \
  "1VVVi7rvpqzDWAkHmybXmMJM2lRjhlaJd" \
  "bundle/opensearch-data.tar.gz" || true

if [ "$FETCH_FAILED" -eq 1 ]; then
  echo ""
  echo "⚠ Some downloads failed. Opening Google Drive so you can download manually."
  N8N_DRIVE_URL="https://drive.google.com/file/d/15jpeU-q4TmAT6QJkGxd75uNrp9vktkim/view"
  OPENSEARCH_DRIVE_URL="https://drive.google.com/file/d/1VVVi7rvpqzDWAkHmybXmMJM2lRjhlaJd/view"
  if command -v open >/dev/null 2>&1; then
    open "$N8N_DRIVE_URL" 2>/dev/null || true
    sleep 1
    open "$OPENSEARCH_DRIVE_URL" 2>/dev/null || true
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$N8N_DRIVE_URL" 2>/dev/null || true
    sleep 1
    xdg-open "$OPENSEARCH_DRIVE_URL" 2>/dev/null || true
  fi
  echo ""
  echo "Manual steps:"
  echo "  1. In the opened Drive tabs, download n8n-data.tar.gz and opensearch-data.tar.gz."
  echo "  2. Place both files inside the 'bundle' folder: $(pwd)/bundle/"
  echo "  3. Re-run bundle_data_setup to continue with restore and container startup."
  echo ""
else
  echo "✅ All bundle files ready."
fi
exit 0

