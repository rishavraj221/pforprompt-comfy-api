#!/usr/bin/env python3
"""
ComfyUI Workflow Converter
Converts full workflow JSON (from first.json) to API prompt format
"""

import json
import sys
from typing import Dict, Any, List, Tuple

def convert_workflow_to_prompt(workflow_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert full workflow JSON to API prompt format
    
    Args:
        workflow_data: Full workflow JSON from ComfyUI (like first.json)
        
    Returns:
        API prompt format ready for /api/prompt endpoint
    """
    
    # Extract nodes and links from workflow
    nodes = workflow_data.get("nodes", [])
    links = workflow_data.get("links", [])
    
    # Create node lookup by ID
    node_lookup = {node["id"]: node for node in nodes}
    
    # Create link mapping: (from_node, from_slot) -> (to_node, to_slot)
    link_map = {}
    for link in links:
        link_id, from_node, from_slot, to_node, to_slot, _ = link
        link_map[(from_node, from_slot)] = (to_node, to_slot)
    
    # Convert each node to API format
    prompt = {}
    
    for node in nodes:
        node_id = str(node["id"])
        node_type = node["type"]
        widgets_values = node.get("widgets_values", [])
        
        # Build inputs dictionary
        inputs = {}
        
        # Process each input
        widget_index = 0
        for input_def in node.get("inputs", []):
            input_name = input_def["name"]
            input_link = input_def.get("link")
            
            if input_link is not None:
                # This input is connected to another node
                # Find the source node and slot
                source_node = None
                source_slot = None
                
                for link in links:
                    if link[0] == input_link:
                        source_node = str(link[1])
                        source_slot = link[2]
                        break
                
                if source_node is not None:
                    inputs[input_name] = [source_node, source_slot]
            else:
                # This is a widget input - get value from widgets_values
                # Find the corresponding widget value by order
                widget_inputs = [inp for inp in node.get("inputs", []) if inp.get("link") is None]
                for i, widget_input in enumerate(widget_inputs):
                    if widget_input["name"] == input_name:
                        if i < len(widgets_values):
                            # Special handling for KSampler which has extra "randomize" value
                            if node_type == "KSampler" and input_name == "steps":
                                # Skip the "randomize" value and get the actual steps value
                                if len(widgets_values) > i + 1:
                                    inputs[input_name] = widgets_values[i + 1]
                            elif node_type == "KSampler" and input_name in ["cfg", "sampler_name", "scheduler", "denoise"]:
                                # Adjust index for these fields due to extra "randomize" value
                                adjusted_index = i + 1
                                if adjusted_index < len(widgets_values):
                                    inputs[input_name] = widgets_values[adjusted_index]
                            else:
                                inputs[input_name] = widgets_values[i]
                        break
        
        # Add the node to prompt
        prompt[node_id] = {
            "class_type": node_type,
            "inputs": inputs
        }
    
    return prompt

def main():
    """Command line interface for the converter"""
    if len(sys.argv) != 2:
        print("Usage: python workflow_converter.py <workflow_file.json>")
        print("Example: python workflow_converter.py user/default/workflows/first.json")
        sys.exit(1)
    
    workflow_file = sys.argv[1]
    
    try:
        # Read the workflow file
        with open(workflow_file, 'r') as f:
            workflow_data = json.load(f)
        
        # Convert to API format
        prompt = convert_workflow_to_prompt(workflow_data)
        
        # Create the full API request
        api_request = {
            "prompt": prompt,
            "client_id": "converted-workflow"
        }
        
        # Output the result
        print(json.dumps(api_request, indent=2))
        
    except FileNotFoundError:
        print(f"Error: File '{workflow_file}' not found")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in '{workflow_file}': {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
