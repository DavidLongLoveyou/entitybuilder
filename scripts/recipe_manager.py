import json
import os
import sys

# Paths based on relative folder
RECIPES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'recipes')

def load_recipe(site_name):
    recipe_path = os.path.join(RECIPES_DIR, f"{site_name}.json")
    if os.path.exists(recipe_path):
        with open(recipe_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None

def save_recipe(site_name, recipe_data):
    os.makedirs(RECIPES_DIR, exist_ok=True)
    recipe_path = os.path.join(RECIPES_DIR, f"{site_name}.json")
    with open(recipe_path, 'w', encoding='utf-8') as f:
        json.dump(recipe_data, f, indent=2, ensure_ascii=False)
    return True

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(json.dumps({"success": False, "error": "Usage: recipe_manager.py [load|save] site_name [json_string]"}))
        sys.exit(1)
        
    action = sys.argv[1]
    site = sys.argv[2]
    
    if action == "load":
        data = load_recipe(site)
        if data:
            print(json.dumps({"success": True, "recipe": data}))
        else:
            print(json.dumps({"success": False, "error": "Recipe not found"}))
            
    elif action == "save":
        if len(sys.argv) < 4:
            print(json.dumps({"success": False, "error": "Save requires json string"}))
            sys.exit(1)
        try:
            recipe_json = json.loads(sys.argv[3])
            save_recipe(site, recipe_json)
            print(json.dumps({"success": True}))
        except json.JSONDecodeError as e:
            print(json.dumps({"success": False, "error": f"Invalid JSON string: {e}"}))
            sys.exit(1)
