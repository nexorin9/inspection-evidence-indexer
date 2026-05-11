# Inspection-Evidence-Indexer (One-Click Evidence Chain Generator for Medical Inspections)

## Project Overview

Reads hospital system ledgers (medical orders, billing, nursing records, lab reports), automatically indexes available materials by inspection checklist items, marks missing items, and outputs a "Material Index + Gap List".

Designed for collaborative/sign-off scenarios, producing output for Medical Insurance Office / Medical Affairs Department to prepare for rectification in advance.

**Core Path**: Rule engine, no LLM in main path

**Tech Stack**: Python CLI + YAML configuration

## Features

- Supports YAML and Excel format inspection checklist parsing
- Supports multiple ledger types: HIS medical orders, billing, nursing records, LIS lab reports
- Automatic evidence chain indexing: multi-dimensional matching by patient ID, time window, field name
- Gap detection: automatically identifies missing materials, calculates gap levels (complete missing / partial missing / suspicious)
- Report generation: supports CLI colored tables and Excel export
- Multi-vendor support: LIS supports field mapping for mainstream vendors like Ruimei, Neusoft, Xinghe

## System Requirements

- Python 3.8+
- Windows / Linux / macOS

## Installation

### Method 1: Install from Source

```bash
# Clone the repository
git clone <repo-url>
cd inspection-evidence-indexer

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
source venv/bin/activate  # Linux/Mac
# or
.\venv\Scripts\activate  # Windows PowerShell
# or
.\venv\Scripts\activate.bat  # Windows CMD

# Install dependencies
pip install -r requirements.txt

# Verify installation
python -m src.cli --version
```

### Method 2: Install with pip (Development Mode)

```bash
# Clone the repository
git clone <repo-url>
cd inspection-evidence-indexer

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac

# Install in development mode
pip install -e .

# Verify installation
inspection-indexer --version
```

## Quick Start

### 1. View Help Information

```bash
python -m src.cli --help
```

### 2. View Supported Formats and Ledger Types

```bash
python -m src.cli info
```

Output example:
```
Inspection Evidence Chain Indexer v1.0.0

Supported inspection checklist formats:
  YAML: .yaml, .yml
  Excel: .xlsx, .xls

Supported ledger types:
  his_orders: HIS Medical Order Ledger
  billing: Billing Ledger
  nursing: Nursing Record Ledger
  lis: LIS Lab Report Ledger

Ledger file naming convention:
  <ledger_type>.csv or <ledger_type>.xlsx
  Example: his_orders.csv, billing.xlsx, nursing.csv, lis.xlsx
```

### 3. Generate Example Files

```bash
python -m src.cli example -o ./examples
```

### 4. Run Example

```bash
# Run with sample data
python -m src.cli run -i data/sample_inspection_list.yaml -l data/
```

## Usage Examples

### Basic Usage

```bash
# Use YAML format inspection checklist (recommended)
python -m src.cli run -i data/sample_inspection_list.yaml -l data/

# Use Excel format inspection checklist
python -m src.cli run -i data/inspection_list.xlsx -l data/

# Output CLI table only (for quick viewing)
python -m src.cli run -i data/sample_inspection_list.yaml -l data/ --format cli

# Output Excel report only (for archiving and sharing)
python -m src.cli run -i data/sample_inspection_list.yaml -l data/ --format excel -o output/report.xlsx
```

### Using Configuration File

```bash
# Run with configuration file (for complex configurations)
python -m src.cli run -c config/default_config.yaml
```

Configuration file example (`config.yaml`):

```yaml
# Inspection checklist file path
inspection_list: ./data/inspection_list.yaml

# Ledger data configuration
ledgers:
  - type: his_orders
    path: ./data/his_orders.csv
  - type: billing
    path: ./data/billing.csv
  - type: nursing
    path: ./data/nursing.csv
  - type: lis
    path: ./data/lis.csv

# Time window configuration (hours)
time_window:
  before: 24
  after: 24

# Output configuration
output:
  format: both
  path: ./report.xlsx
```

### Advanced Usage

```bash
# Show verbose logs (for debugging)
python -m src.cli run -i data/sample_inspection_list.yaml -l data/ --verbose

# Load only specific ledger types (faster processing)
python -m src.cli run -i data/sample_inspection_list.yaml -l data/ --ledger-types his_orders,billing

# Custom time window (expand matching range)
python -m src.cli run -i data/sample_inspection_list.yaml -l data/ --time-window-before 48 --time-window-after 12

# Validate inspection checklist format (check if file is correct)
python -m src.cli validate -i data/sample_inspection_list.yaml
```

### Ledger File Naming Convention

Ledger files should be named according to the following rules and placed in the ledger directory:

| Ledger Type | File Name | Description | Required Fields |
|-------------|-----------|-------------|-----------------|
| HIS Orders | `his_orders.csv` or `his_orders.xlsx` | Medical order execution records | Patient ID, Order Time, Order Content |
| Billing | `billing.csv` or `billing.xlsx` | Inpatient/outpatient fee records | Patient ID, Billing Time, Item Name, Amount |
| Nursing | `nursing.csv` or `nursing.xlsx` | Nursing records, temperature charts, etc. | Patient ID, Record Time, Record Type |
| LIS | `lis.csv` or `lis.xlsx` | Lab reports | Patient ID, Test Time, Test Item, Result |

**For more detailed examples, see [EXAMPLES.md](EXAMPLES.md)**

## Project Structure

```
inspection-evidence-indexer/
├── data/                     # Sample data
│   ├── sample_inspection_list.yaml  # Sample inspection checklist
│   ├── his_orders.csv        # Sample HIS order data
│   ├── billing.csv           # Sample billing data
│   ├── nursing.csv           # Sample nursing records
│   └── lis.csv               # Sample LIS data
├── config/                   # Configuration files
│   └── default_config.yaml   # Default configuration
├── src/                      # Source code
│   ├── cli.py                # CLI entry point
│   ├── parser_factory.py     # Checklist parser factory
│   ├── inspection_list_parser.py  # YAML parser
│   ├── excel_parser.py       # Excel parser
│   ├── ledger_factory.py     # Ledger loader factory
│   ├── ledger_loader.py      # HIS order loader
│   ├── billing_loader.py     # Billing loader
│   ├── nursing_loader.py     # Nursing record loader
│   ├── lis_loader.py         # LIS loader
│   ├── index_engine.py       # Evidence chain index engine
│   ├── report_generator.py   # Report generator
│   ├── config_manager.py     # Configuration management
│   ├── exceptions.py         # Exception definitions
│   └── logger.py             # Logging module
├── tests/                    # Test files
├── requirements.txt          # Python dependencies
├── pyproject.toml            # Project configuration
├── README.md                 # Chinese documentation (this file)
├── EXAMPLES.md               # Detailed usage examples
├── CONFIG.md                 # Configuration documentation
└── ARCHITECTURE.md           # System architecture documentation
```

## Configuration

Configuration files use YAML format and contain the following main configuration sections:

| Section | Description | Required |
|---------|-------------|----------|
| `inspection_list` | Inspection checklist file path | Yes |
| `ledgers` | Ledger data configuration list | Yes |
| `time_window` | Time window configuration (hours) | No |
| `output` | Output format and path configuration | No |
| `gap_thresholds` | Gap level thresholds | No |
| `field_mappings` | Field name mapping configuration | No |

**For detailed configuration documentation, see [CONFIG.md](CONFIG.md)**

## Output Example

### CLI Output Example

```
╭─────────────────── Inspection Evidence Chain Index Report ───────────────────╮
│ Total Items: 15                                               │
│ Matched: 12                                                   │
│ Partial Match: 1                                              │
│ Gaps: 2                                                       │
│ Completeness: 80.0%                                           │
╰──────────────────────────────────────────────────────────────────────────────╯

┏━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┓
┃ No. ┃ Item ID     ┃ Category ┃ Status   ┃ Gap Level┃
┡━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━┩
│ 1  │ ORD-001     │ Order Mgmt│ ✓ Matched │ -        │
│ 2  │ BILL-001    │ Fee Mgmt  │ ⚠ Partial │ Medium   │
│ 3  │ GAP-001     │ Gap Test  │ ✗ Missing │ High     │
└────┴──────────────┴──────────┴──────────┴──────────┘
```

### Excel Output Structure

Excel report contains three worksheets:

1. **Summary**: Index statistics, gap details, category statistics
2. **Index**: Checklist item matching details, match rate, data sources
3. **Gaps**: Missing items list, priority, suggested actions

Gap level color coding:
- 🟢 Green: No gap
- 🟡 Yellow: Partial missing
- 🔴 Red: Complete missing
- 🟣 Purple: Suspicious data

## Use Cases

| Scenario | Description |
|----------|-------------|
| Pre-inspection material self-check for Medical Insurance Office | Quickly identify material gaps, prepare for rectification in advance |
| Medical inspection preparation for Medical Affairs Department | Systematically organize evidence materials |
| Department reconciliation and rectification follow-up | Statistics by department, assign rectification tasks |
| Regulatory compliance documentation organization | Automated material indexing, improve efficiency |
| Hospital accreditation material preparation | Organize supporting materials by inspection items |

## Performance Metrics

| Data Scale | Processing Time | Memory Usage |
|------------|-----------------|--------------|
| Small (3,600 records) | < 1 second | < 50 MB |
| Large (85,000 records) | < 140 seconds | < 70 MB |

## System Architecture

**For detailed architecture documentation, see [ARCHITECTURE.md](ARCHITECTURE.md)**

Core modules:
- **CLI Layer**: Parameter parsing, command routing
- **Checklist Parser Layer**: YAML/Excel format parsing
- **Ledger Loader Layer**: Multi-type ledger data loading
- **Index Engine Layer**: Evidence chain matching, gap detection
- **Report Generator Layer**: CLI/Excel report output

## FAQ

### Q1: Ledger file not found?

Ensure ledger files are named correctly (e.g., `his_orders.csv`) and placed in the correct directory.

### Q2: Field mapping not working?

Check if `field_mappings` in the configuration file matches the actual column names in the ledger file.

### Q3: Time window not matching records?

Try increasing the `--time-window-before` and `--time-window-after` parameter values.

### Q4: How to add custom ledger types?

Currently 4 ledger types are supported. For extensions, refer to the extension guide in [ARCHITECTURE.md](ARCHITECTURE.md).

## Development and Testing

```bash
# Run all tests
pytest tests/

# Run specific tests
pytest tests/test_index_engine.py -v

# Run performance tests
pytest tests/performance_test.py -v

# Code coverage
pytest --cov=src tests/
```

## Changelog

### v1.0.0 (2026-05-12)

- Initial release
- Support for YAML/Excel inspection checklist parsing
- Support for HIS orders, billing, nursing, LIS ledger types
- Implementation of multi-dimensional evidence chain matching
- Implementation of gap detection and priority ranking
- Support for CLI colored tables and Excel report output

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
