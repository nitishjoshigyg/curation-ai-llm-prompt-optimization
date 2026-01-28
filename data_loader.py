"""
Data loading utilities for labeled CSV data.
"""

from typing import List, Dict
import pandas as pd


def load_labeled_data(csv_path: str) -> List[Dict[str, str]]:
    """
    Load labeled data from CSV file.
    
    Args:
        csv_path: Path to CSV file with 'input' and 'label' columns
        
    Returns:
        List of dicts with 'input' and 'label' keys
        
    Raises:
        ValueError: If required columns are missing
    """
    df = pd.read_csv(csv_path)
    
    # Normalize column names (case-insensitive)
    df.columns = df.columns.str.lower().str.strip()
    
    # Check for required columns
    if 'input' not in df.columns:
        raise ValueError("CSV must contain an 'input' column")
    if 'label' not in df.columns:
        raise ValueError("CSV must contain a 'label' column")
    
    # Convert to list of dicts
    data = []
    for _, row in df.iterrows():
        data.append({
            'input': str(row['input']),
            'label': str(row['label'])
        })
    
    return data
