#!/usr/bin/env bash
# Audio-to-Musical-Road Engineering System - Quick Start Walkthrough
# This script demonstrates the basic workflow

set -euo pipefail

echo "=== Audio-to-Musical-Road Engineering System ==="
echo "Quick Start Walkthrough"
echo ""

# Check if road command is available
if ! command -v road &> /dev/null; then
    echo "Installing package..."
    uv sync --all-extras
    echo ""
fi

echo "1. Checking version and safety banner"
road version
echo ""

echo "2. Running environment health check (road doctor)"
road doctor --verbose || true
echo ""

echo "3. Validating example melody"
road melody validate examples/reference_melody.csv
echo ""

echo "4. Compiling melody to road groove layout"
road compile examples/reference_melody.csv \
    --speed-kmh 50 \
    --width-mm 10 \
    --depth-mm 20 \
    --out ./output \
    --project-out ./project_output
echo ""

echo "5. Checking constraint report"
echo "   (hard failures would be shown above if any)"
echo ""

echo "6. Exporting layout SVG"
road export ./project_output/project.json \
    --out ./svg_output
echo ""

echo "7. Running validation analyses"
road validation sensitivity ./project_output/project.json
echo ""

road validation uncertainty ./project_output/project.json
echo ""

road validation benchmark ./project_output/project.json
echo ""

echo "8. Generating full validation report"
road validation report ./project_output/project.json \
    --out ./report_output
echo ""

echo "9. Reproducing project for verification"
road reproduce ./project_output/project.json
echo ""

echo "=== Walkthrough Complete ==="
echo ""
echo "Output files:"
echo "  - ./output/chainage.csv       (groove chainage data)"
echo "  - ./project_output/project.json   (complete project)"
echo "  - ./svg_output/layout.svg     (visual layout)"
echo "  - ./report_output/validation_report.md (validation report)"
echo ""
echo "Theoretical proposal — not a construction specification."
echo "Requires professional civil, traffic, acoustics, and safety engineering review."