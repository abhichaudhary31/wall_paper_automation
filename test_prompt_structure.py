#!/usr/bin/env python3
"""
Test script to show how prompts are constructed from the new JSON structure
"""

import json
import sys
import os

def display_prompt_preview(prompt_data):
    """Display a preview of the prompt components"""
    print("📝 Prompt Components:")
    
    if prompt_data.get('description'):
        desc = prompt_data['description']
        print(f"   📖 Description: {desc}")
    
    if prompt_data.get('final_combined_prompt'):
        main_prompt = prompt_data['final_combined_prompt']
        print(f"   🎨 Main Prompt: {main_prompt}")
    
    if prompt_data.get('negative_prompt'):
        neg_prompt = prompt_data['negative_prompt']
        print(f"   ❌ Negative Prompt: {neg_prompt}")
    
    print()

def create_full_prompt(prompt_data):
    """Create the final prompt that gets sent to image generation"""
    prompt_parts = []
    
    # Add description as context
    if prompt_data.get('description'):
        prompt_parts.append(f"Context: {prompt_data['description']}")
    
    # Add the main prompt
    if prompt_data.get('final_combined_prompt'):
        prompt_parts.append(prompt_data['final_combined_prompt'])
    
    # Add negative prompt guidance
    if prompt_data.get('negative_prompt'):
        prompt_parts.append(f"Important: Avoid these elements: {prompt_data['negative_prompt']}")
    
    # Combine all parts
    return ". ".join(prompt_parts) if prompt_parts else "Generate an image"

def main():
    # Load test data
    with open('test_prompts_1724117890.json', 'r') as f:
        prompts = json.load(f)
    
    for prompt_data in prompts:
        print("=" * 80)
        print(f"PROMPT {prompt_data['prompt_number']}: {prompt_data['prompt_title']}")
        print("=" * 80)
        
        # Show individual components
        display_prompt_preview(prompt_data)
        
        # Show final combined prompt
        final_prompt = create_full_prompt(prompt_data)
        print("🔥 FINAL PROMPT SENT TO IMAGE GENERATOR:")
        print("-" * 50)
        print(final_prompt)
        print("-" * 50)
        print(f"Character count: {len(final_prompt)}")
        print()

if __name__ == "__main__":
    main()
