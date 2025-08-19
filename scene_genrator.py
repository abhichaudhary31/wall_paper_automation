import json
import os
import time
import subprocess
import tempfile
from pathlib import Path

# --- CONFIGURATION ---
OUTPUT_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "scene_data_wall")
GENERATED_IMAGES_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "prompt_images")
IMAGE_GENERATION_SCRIPT = "image_genrator.py"

# Create directories
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(GENERATED_IMAGES_DIR, exist_ok=True)

def find_latest_prompt_file():
    """Find the most recent prompt data JSON file"""
    prompt_files = []
    
    if not os.path.exists(OUTPUT_DIR):
        print(f"❌ Prompt data directory not found: {OUTPUT_DIR}")
        return None
    
    for file in os.listdir(OUTPUT_DIR):
        if file.endswith('.json') and 'prompts' in file:
            filepath = os.path.join(OUTPUT_DIR, file)
            prompt_files.append((filepath, os.path.getmtime(filepath)))
    
    if not prompt_files:
        print(f"❌ No prompt JSON files found in {OUTPUT_DIR}")
        return None
    
    # Return the most recent file
    latest_file = max(prompt_files, key=lambda x: x[1])[0]
    print(f"📋 Found {len(prompt_files)} prompt file(s), using latest: {os.path.basename(latest_file)}")
    return latest_file

def load_prompt_data(filepath):
    """Load prompt data from JSON file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading prompt data: {e}")
        return None

def display_prompt_preview(prompt_data):
    """Display a preview of the prompt components"""
    print("📝 Prompt Components:")
    
    if prompt_data.get('description'):
        desc = prompt_data['description']
        print(f"   📖 Description: {desc[:100]}{'...' if len(desc) > 100 else ''}")
    
    if prompt_data.get('final_combined_prompt'):
        main_prompt = prompt_data['final_combined_prompt']
        print(f"   🎨 Main Prompt: {main_prompt[:150]}{'...' if len(main_prompt) > 150 else ''}")
    
    if prompt_data.get('negative_prompt'):
        neg_prompt = prompt_data['negative_prompt']
        print(f"   ❌ Negative Prompt: {neg_prompt[:100]}{'...' if len(neg_prompt) > 100 else ''}")
    
    print()

def create_image_generation_prompt(prompt_data):
    """Create a comprehensive image generation prompt from prompt data"""
    prompt_parts = []
    
    # Add description if available
    if prompt_data.get('description'):
        prompt_parts.append(f"Description: {prompt_data['description']}")
    
    # Add the main final_combined_prompt
    if prompt_data.get('final_combined_prompt'):
        prompt_parts.append(prompt_data['final_combined_prompt'])
    
    # Add negative prompt information (as a comment for reference)
    if prompt_data.get('negative_prompt'):
        prompt_parts.append(f"Negative Prompt (avoid these): {prompt_data['negative_prompt']}")
    
    # Fallback: combine available elements if no final_combined_prompt
    if not prompt_data.get('final_combined_prompt'):
        if prompt_data.get('prompt_title'):
            prompt_parts.append(prompt_data['prompt_title'])
    
    # Join all parts
    if prompt_parts:
        full_prompt = ". ".join(prompt_parts)
        return full_prompt.strip()
    
    return "Generate an image based on the provided prompt data"

def create_modified_image_script(original_script_path, prompt_data, prompt_number, prompt_title):
    """Create a temporary version of the image generation script with custom prompt"""
    
    # Read the original script
    with open(original_script_path, 'r', encoding='utf-8') as f:
        script_content = f.read()
    
    # Create comprehensive prompt from all available data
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
    full_prompt = ". ".join(prompt_parts) if prompt_parts else "Generate an image"
    
    # Find and replace the prompt_text assignment
    import re
    
    # Pattern to match the prompt_text assignment
    pattern = r'prompt_text\s*=\s*"[^"]*"'
    
    # Create the new prompt assignment with proper escaping
    escaped_prompt = full_prompt.replace('"', '\\"').replace('\n', '\\n')
    new_assignment = f'prompt_text = "{escaped_prompt}"'
    
    # Replace the prompt assignment
    modified_content = re.sub(pattern, new_assignment, script_content, flags=re.DOTALL)
    
    # Also modify the download directory to be prompt-specific
    prompt_folder = f"prompt_{prompt_number:02d}_{prompt_title.replace(' ', '_').replace('/', '_').replace('(', '').replace(')', '').replace(':', '').replace('?', '').replace('!', '')}"
    prompt_download_dir = os.path.join(GENERATED_IMAGES_DIR, prompt_folder)
    os.makedirs(prompt_download_dir, exist_ok=True)
    
    # Replace the DOWNLOAD_DIR assignment - be very specific to avoid the prefs section
    new_download_dir = f'DOWNLOAD_DIR = "{prompt_download_dir}"'
    
    # Split into lines for precise replacement
    lines = modified_content.split('\n')
    replaced = False
    
    for i, line in enumerate(lines):
        # Look for the exact DOWNLOAD_DIR line (not in prefs)
        if line.strip().startswith('DOWNLOAD_DIR = os.path.join(os.path.expanduser'):
            lines[i] = new_download_dir
            print(f"Replaced DOWNLOAD_DIR line: {line.strip()}")
            replaced = True
            break
    
    if not replaced:
        print("Warning: Could not find DOWNLOAD_DIR line to replace")
    
    modified_content = '\n'.join(lines)
    
    # Create temporary script file
    temp_script = tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8')
    temp_script.write(modified_content)
    temp_script.close()
    
    return temp_script.name, prompt_download_dir

def run_image_generation(script_path, prompt_number, prompt_title):
    """Run the image generation script"""
    print(f"\n--- Generating image for Prompt {prompt_number}: {prompt_title} ---")
    
    try:
        # Get the Python executable path
        python_path = "python3"
        
        # Run the script with real-time output (no capture_output)
        print(f"🚀 Starting image generation for Prompt {prompt_number}...")
        result = subprocess.run([python_path, script_path], 
                              timeout=300)  # 5 minute timeout, removed capture_output=True
        
        print(f"\n✅ Image generation process completed for Prompt {prompt_number}")
        print(f"Return code: {result.returncode}")
            
        return result.returncode == 0
        
    except subprocess.TimeoutExpired:
        print(f"⏰ Timeout: Image generation for Prompt {prompt_number} took too long")
        return False
    except Exception as e:
        print(f"❌ Error running image generation for Prompt {prompt_number}: {e}")
        return False

def generate_images_from_prompts(prompts):
    """Generate images for all prompts"""
    print(f"\n=== Starting image generation for {len(prompts)} prompts ===")
    
    successful_generations = 0
    
    for i, prompt_data in enumerate(prompts):
        prompt_number = prompt_data.get('prompt_number', i + 1)
        prompt_title = prompt_data.get('prompt_title', f'Prompt {prompt_number}')
        
        print(f"\n[{i+1}/{len(prompts)}] Processing Prompt {prompt_number}: {prompt_title}")
        
        # Display detailed prompt information
        display_prompt_preview(prompt_data)
        
        # Create modified script with all prompt data
        temp_script_path, prompt_dir = create_modified_image_script(
            IMAGE_GENERATION_SCRIPT, 
            prompt_data,  # Pass the full prompt data object
            prompt_number, 
            prompt_title
        )
        
        try:
            # Run image generation
            success = run_image_generation(temp_script_path, prompt_number, prompt_title)
            
            if success:
                successful_generations += 1
                print(f"✓ Successfully generated image for Prompt {prompt_number}")
                print(f"  Check folder: {prompt_dir}")
            else:
                print(f"✗ Failed to generate image for Prompt {prompt_number}")
            
            # Clean up temporary script
            os.unlink(temp_script_path)
            
            # Wait between generations to avoid overwhelming the system
            if i < len(prompts) - 1:  # Don't wait after the last prompt
                print("Waiting 30 seconds before next generation...")
                time.sleep(30)
                
        except Exception as e:
            print(f"Error processing Prompt {prompt_number}: {e}")
            # Clean up temporary script
            try:
                os.unlink(temp_script_path)
            except:
                pass
    
    print(f"\n=== Image Generation Complete ===")
    print(f"Successfully generated: {successful_generations}/{len(prompts)} images")
    print(f"Images saved in: {GENERATED_IMAGES_DIR}")
    return successful_generations

def main():
    print("=== Automatic Prompt Image Generator ===")
    print("Automatically finding latest prompt data and generating images...")
    
    # Automatically find and use the latest prompt file
    latest_file = find_latest_prompt_file()
    
    if not latest_file:
        print("❌ No prompt files found. Please run gemini_scene_extractor.py first to generate prompt data.")
        return
    
    print(f"📄 Using latest prompt file: {os.path.basename(latest_file)}")
    
    # Load prompt data automatically
    prompts = load_prompt_data(latest_file)
    
    if not prompts:
        print("❌ Failed to load prompt data.")
        return
    
    print(f"✅ Loaded {len(prompts)} prompts:")
    for prompt in prompts:
        print(f"   Prompt {prompt.get('prompt_number', '?')}: {prompt.get('prompt_title', 'Untitled')}")
    
    # Check if image generation script exists
    if not os.path.exists(IMAGE_GENERATION_SCRIPT):
        print(f"❌ Error: {IMAGE_GENERATION_SCRIPT} not found in current directory.")
        return
    
    # Auto-confirm and start generation
    print(f"\n🚀 Auto-starting image generation for {len(prompts)} prompts...")
    print(f"⏱️  Estimated time: {len(prompts) * 3} minutes")
    print("🔥 Starting automatic generation in 3 seconds...")
    time.sleep(3)
    
    # Start image generation automatically
    successful_count = generate_images_from_prompts(prompts)
    
    print(f"\n🎉 Generation completed!")
    print(f"✅ Successfully generated {successful_count}/{len(prompts)} images")
    print(f"📁 Check output directory: {GENERATED_IMAGES_DIR}")

if __name__ == "__main__":
    main()
