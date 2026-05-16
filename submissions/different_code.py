import json

def load_config(filepath):
    with open(filepath, 'r') as f:
        return json.load(f)

def save_config(filepath, data):
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2)

class ConfigManager:
    def __init__(self, config_path):
        self.path = config_path
        self.config = {}
    
    def get(self, key, default=None):
        return self.config.get(key, default)
    
    def set(self, key, value):
        self.config[key] = value
    
    def load(self):
        self.config = load_config(self.path)
    
    def save(self):
        save_config(self.path, self.config)

if __name__ == "__main__":
    cm = ConfigManager("config.json")
    cm.set("debug", True)
    cm.set("max_retries", 3)
    print("Config saved")
