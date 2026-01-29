"""
Data loading utilities for labeled CSV data and Tour data.
"""

from typing import List, Dict, Optional
import json
import pandas as pd


def load_labeled_data(csv_path: str) -> List[Dict[str, str]]:
    """
    Load labeled data from CSV or JSON file.
    
    Args:
        csv_path: Path to CSV/JSON file with 'input'/'tour' and 'label' columns
        
    Returns:
        List of dicts with 'input'/'tour' and 'label' keys
        
    Raises:
        ValueError: If required columns are missing
    """
    if csv_path.endswith('.json'):
        # Load from JSON
        with open(csv_path, 'r') as f:
            data = json.load(f)
        
        if not isinstance(data, list):
            raise ValueError("JSON file must contain a list of objects")
        
        if len(data) == 0:
            return []
        
        # Check first item to determine format
        first_item = data[0]
        
        # Normalize the data
        result = []
        for item in data:
            # Preserve split_type if it exists
            split_type = item.get('split_type')
            
            # Check if it's already wrapped (has 'tour' or 'input' key)
            if 'tour' in item:
                result_item = {
                    'tour': item['tour'],
                    'label': str(item.get('label', '')).strip().lower()
                }
                if split_type:
                    result_item['split_type'] = str(split_type).strip().lower()
                result.append(result_item)
            elif 'input' in item:
                result_item = {
                    'input': str(item['input']),
                    'label': str(item.get('label', '')).strip().lower()
                }
                if split_type:
                    result_item['split_type'] = str(split_type).strip().lower()
                result.append(result_item)
            # Check if it's raw tour data (from tour_data_loader.py)
            # Tour objects have tour_id and other tour fields
            elif 'tour_id' in item:
                # This is raw tour data - wrap it in 'tour' key
                # Use 'reject' column as label if available
                label_value = None
                if 'reject' in item:
                    # Convert reject boolean to ViolationBool enum values
                    # reject=True means IS_VIOLATION, reject=False means NO_VIOLATION
                    reject_val = item['reject']
                    if isinstance(reject_val, bool):
                        label_value = 'is_violation' if reject_val else 'no_violation'
                    elif isinstance(reject_val, str):
                        reject_str = reject_val.strip().lower()
                        # Normalize string values
                        if reject_str in ['true', 'yes', '1', 'is_violation', 'violation']:
                            label_value = 'is_violation'
                        elif reject_str in ['false', 'no', '0', 'no_violation', 'no violation']:
                            label_value = 'no_violation'
                        else:
                            label_value = reject_str
                    else:
                        # Handle other types (int, etc.) - treat truthy as is_violation
                        label_value = 'is_violation' if reject_val else 'no_violation'
                elif 'label' in item:
                    label_value = str(item.get('label', '')).strip().lower()
                else:
                    label_value = 'unknown'
                
                result_item = {
                    'tour': item,  # The entire item is the tour
                    'label': label_value
                }
                # Preserve split_type if it exists in the item (for raw tour data)
                split_type_raw = item.get('split_type')
                if split_type_raw:
                    result_item['split_type'] = str(split_type_raw).strip().lower()
                result.append(result_item)
            else:
                raise ValueError(
                    f"JSON items must contain either 'input', 'tour', or 'tour_id' field. "
                    f"Found keys: {list(item.keys())[:10]}"
                )
        
        return result
    else:
        # Load from CSV
        df = pd.read_csv(csv_path)
        
        # Normalize column names (case-insensitive)
        df.columns = df.columns.str.lower().str.strip()
        
        # Check for required columns
        if 'input' not in df.columns and 'tour' not in df.columns:
            raise ValueError("CSV must contain either an 'input' or 'tour' column")
        if 'label' not in df.columns:
            raise ValueError("CSV must contain a 'label' column")
        
        # Convert to list of dicts
        data = []
        for _, row in df.iterrows():
            item = {'label': str(row['label'])}
            
            if 'tour' in df.columns:
                # Handle tour column - could be JSON string
                tour_val = row['tour']
                if isinstance(tour_val, str):
                    try:
                        tour_val = json.loads(tour_val)
                    except json.JSONDecodeError:
                        pass  # Keep as string
                item['tour'] = tour_val
            else:
                item['input'] = str(row['input'])
            
            # Preserve split_type if it exists in CSV
            if 'split_type' in df.columns:
                item['split_type'] = str(row['split_type']).strip().lower()
            
            data.append(item)
        
        return data


def load_tour_data_with_labels(
    tour_data_path: str,
    labels_path: Optional[str] = None,
    tour_id_col: str = "tour_id",
    label_col: str = "label"
) -> List[Dict]:
    """
    Load tour data from JSON (from tour_data_loader) and combine with labels.
    
    Args:
        tour_data_path: Path to JSON file with tour data (from tour_data_loader)
        labels_path: Optional path to CSV/JSON with labels. If None, assumes labels are in tour data.
        tour_id_col: Column name for tour ID in labels file
        label_col: Column name for label in labels file
        
    Returns:
        List of dicts with 'tour' and 'label' keys
    """
    # Load tour data
    with open(tour_data_path, 'r') as f:
        tour_data = json.load(f)
    
    # Load labels if provided
    labels_dict = {}
    if labels_path:
        if labels_path.endswith('.json'):
            with open(labels_path, 'r') as f:
                labels_data = json.load(f)
                if isinstance(labels_data, list):
                    labels_dict = {item[tour_id_col]: item[label_col] for item in labels_data}
                else:
                    labels_dict = labels_data
        else:
            # CSV file
            df = pd.read_csv(labels_path)
            df.columns = df.columns.str.lower().str.strip()
            labels_dict = dict(zip(df[tour_id_col], df[label_col]))
    
    # Combine tour data with labels
    result = []
    for tour in tour_data:
        tour_id = tour.get('tour_id')
        
        # Get label from labels file or tour data
        if labels_dict:
            label = labels_dict.get(tour_id, tour.get(label_col, 'unknown'))
        else:
            label = tour.get(label_col, 'unknown')
        
        result.append({
            'tour': tour,
            'label': str(label).strip().lower()
        })
    
    return result
