from rapidfuzz import fuzz
from typing import Dict, Optional
import pandas as pd
import logging

logger = logging.getLogger(__name__)


class MappingEngine:
    """
    Intelligent column mapping engine with fuzzy matching
    Handles varying column names across different Excel files
    """

    def __init__(self):
        # Required canonical field mappings - only these will be auto-mapped
        # Other columns will default to "skip"
        self.required_fields = [
            'program_name',
            'output_name',
            'validation_program_name',
            'validation_output_name',
            'validator_name',
            'validation_status'
        ]

        # Canonical field mappings with variations
        self.canonical_mappings = {
            'program_name': [
                'Programs', 'Program Name', 'Program',
                'Product Programs', 'Product Program Name',
                'Program File', 'SAS Program'
            ],
            'output_name': [
                'Output', 'Output Name', 'Product Output',
                'Output File', 'Output Files'
            ],
            'validation_program_name': [
                'Validation Programs', 'Validation Program Name',
                'Validation Program', 'Val Program',
                'QC Program', 'QC Programs'
            ],
            'validation_output_name': [
                'Validation Output', 'Validation Output Name',
                'Val Output', 'QC Output', 'QC Output Name'
            ],
            'validator_name': [
                'Validation programmer', 'Validator',
                'QC Programmer', 'Validation Programmer Name',
                'QC programmer', 'Reviewer', 'QC Name'
            ],
            'validation_status': [
                'Validation Status', 'QC Status', 'Status',
                'Validation Result', 'Val Status',
                'QC Result', 'Product Status'
            ],
            'validation_date': [
                'Validation complete date', 'QC complete date',
                'QC date', 'Validation Date', 'Val Date',
                'Completion Date', 'Complete Date'
            ],
            'comments': [
                'Validation comments', 'QC comments',
                'QC Comment', 'Comments', 'Notes',
                'Remarks', 'Validation Notes'
            ],
            'domain': [
                'Domain', 'Dataset Domain', 'Domain Name'
            ],
            'tfl_no': [
                'TFL NO', 'TFL Number', 'Table Number',
                'Figure Number', 'Listing Number'
            ],
            'description': [
                'Description', 'Table Title', 'Title',
                'Output Description', 'Output Title'
            ]
        }

    def fuzzy_match(self, column_name: str) -> Dict:
        """
        Fuzzy match a column name to canonical field
        Only auto-maps required fields; others default to skip
        Returns mapping with confidence score
        """
        best_match = None
        best_score = 0
        matched_with = ""

        # Try exact match first (case-insensitive)
        column_lower = column_name.lower().strip()

        for canonical, variations in self.canonical_mappings.items():
            for variation in variations:
                variation_lower = variation.lower().strip()

                # Exact match
                if column_lower == variation_lower:
                    return {
                        'original': column_name,
                        'canonical': canonical,
                        'confidence': 1.0,
                        'matched_with': variation,
                        'method': 'exact',
                        'requires_verification': False
                    }

                # Fuzzy match
                score = fuzz.ratio(column_lower, variation_lower)

                if score > best_score:
                    best_score = score
                    best_match = canonical
                    matched_with = variation

        # Higher threshold for non-required fields
        # Required fields: 60% threshold
        # Optional fields: 85% threshold (stricter) or skip
        if best_match in self.required_fields:
            threshold = 60
        else:
            threshold = 85  # Much stricter for optional fields

        if best_score < threshold:
            # For non-required fields below threshold, return skip
            return {
                'original': column_name,
                'canonical': None,  # Skip this column
                'confidence': 0.0,
                'matched_with': '',
                'method': 'skip',
                'requires_verification': False
            }

        return {
            'original': column_name,
            'canonical': best_match,
            'confidence': best_score / 100.0,
            'matched_with': matched_with,
            'method': 'fuzzy' if best_match else 'no_match',
            'requires_verification': True  # Always require user verification
        }

    def profile_column(self, series: pd.Series) -> Dict:
        """
        Analyze column content to assist mapping
        Detects file types, dates, status values, etc.
        """
        if series.empty:
            return {'empty': True}

        # Remove NaN values for analysis
        clean_series = series.dropna()

        if len(clean_series) == 0:
            return {'empty': True}

        profile = {
            'empty': False,
            'has_sas_files': clean_series.astype(str).str.contains(r'\.sas$', case=False, regex=True).any(),
            'has_rtf_files': clean_series.astype(str).str.contains(r'\.rtf$', case=False, regex=True).any(),
            'has_pdf_files': clean_series.astype(str).str.contains(r'\.pdf$', case=False, regex=True).any(),
            'has_sas7bdat': clean_series.astype(str).str.contains(r'\.sas7bdat$', case=False, regex=True).any(),
            'has_dates': pd.to_datetime(clean_series, errors='coerce').notna().sum() > len(clean_series) * 0.5,
            'has_pass_fail': clean_series.astype(str).str.upper().isin(['PASS', 'FAIL', 'PASSED', 'FAILED']).any(),
            'has_pending': clean_series.astype(str).str.upper().str.contains('PENDING', case=False, na=False).any(),
            'unique_ratio': clean_series.nunique() / len(clean_series),
            'sample_values': clean_series.head(3).tolist()
        }

        return profile


def apply_column_mappings(df: pd.DataFrame, mappings: Dict) -> pd.DataFrame:
    """
    Rename columns based on verified mappings
    Returns DataFrame with canonical column names
    Handles duplicate target columns by keeping only the first mapping
    """
    rename_dict = {}
    canonical_used = set()

    for original, mapping_info in mappings.items():
        if isinstance(mapping_info, dict) and mapping_info.get('canonical'):
            canonical = mapping_info['canonical']

            # Skip if this canonical name is already used (avoid duplicate columns)
            if canonical in canonical_used:
                logger.warning(f"Skipping duplicate mapping: {original} -> {canonical}")
                continue

            rename_dict[original] = canonical
            canonical_used.add(canonical)

    logger.info(f"Applying column mappings: {rename_dict}")

    # Rename columns
    df_renamed = df.rename(columns=rename_dict)

    # Ensure we don't have duplicate columns
    if df_renamed.columns.duplicated().any():
        logger.warning("Duplicate columns detected, keeping first occurrence")
        df_renamed = df_renamed.loc[:, ~df_renamed.columns.duplicated()]

    return df_renamed


def filter_pass_only(df: pd.DataFrame) -> Dict:
    """
    Filter dataframe to Pass status only
    Returns filtered data and summary statistics
    """
    summary = {"pass": 0, "fail": 0, "pending": 0}

    if 'validation_status' not in df.columns:
        logger.warning("No validation_status column found, returning all data")
        return {"data": df, "summary": summary}

    # Normalize status values
    df = df.copy()
    df['validation_status'] = df['validation_status'].fillna('PENDING')
    df['validation_status'] = df['validation_status'].astype(str).str.upper().str.strip()

    # Count statuses
    status_counts = df['validation_status'].value_counts()

    # Filter to Pass only
    pass_statuses = ['PASS', 'PASSED']
    fail_statuses = ['FAIL', 'FAILED']

    pass_df = df[df['validation_status'].isin(pass_statuses)].copy()

    summary['pass'] = len(pass_df)
    summary['fail'] = sum(status_counts.get(status, 0) for status in fail_statuses)
    summary['pending'] = len(df) - summary['pass'] - summary['fail']

    logger.info(f"Filtering summary - Pass: {summary['pass']}, Fail: {summary['fail']}, Pending: {summary['pending']}")

    return {"data": pass_df, "summary": summary}
