#!/usr/bin/env python3
"""
Quick verification that environments are properly configured
"""

import os
import yaml

def check_config_file(env_name):
    """Check if configuration file exists and is valid."""
    config_file = f"config/{env_name}.yaml"
    
    if not os.path.exists(config_file):
        print(f"❌ {env_name}: Configuration file missing: {config_file}")
        return False
    
    try:
        with open(config_file, 'r') as f:
            config = yaml.safe_load(f)
        
        # Check required sections
        required_sections = ['database', 'api', 'security']
        missing_sections = [section for section in required_sections if section not in config]
        
        if missing_sections:
            print(f"❌ {env_name}: Missing configuration sections: {missing_sections}")
            return False
        
        # Check API configuration
        api_config = config.get('api', {})
        port = api_config.get('port', 'undefined')
        host = api_config.get('host', 'undefined')
        
        print(f"✅ {env_name}: Valid config - Host: {host}, Port: {port}")
        return True
        
    except Exception as e:
        print(f"❌ {env_name}: Error reading config - {e}")
        return False

def main():
    """Main verification function."""
    print("🔍 KYC Verification API - Environment Configuration Check")
    print("=" * 60)
    
    environments = ['local', 'development', 'production']
    results = {}
    
    for env in environments:
        results[env] = check_config_file(env)
    
    print("\n📊 Configuration Summary:")
    print("-" * 30)
    for env, valid in results.items():
        status = "✅ VALID" if valid else "❌ INVALID"
        print(f"{env:12} : {status}")
    
    print("\n🚀 Usage Examples:")
    print("-" * 20)
    print("# Start with local environment:")
    print("./start.sh local")
    print("\n# Start with development environment:")
    print("./start.sh dev")
    print("\n# Start with production environment:")
    print("./start.sh prod")
    
    print("\n# Direct Python execution:")
    print("python3 simple_server.py local")
    print("python3 src/api/app.py development")

if __name__ == "__main__":
    main()