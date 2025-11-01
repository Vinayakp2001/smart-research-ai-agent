"""Setup script for the LLM Agent project."""

import os
import shutil

def create_env_file():
    """Create .env file from template if it doesn't exist."""
    
    if os.path.exists('.env'):
        print("✅ .env file already exists")
        return
    
    if os.path.exists('env_example.txt'):
        shutil.copy('env_example.txt', '.env')
        print("✅ Created .env file from template")
        print("🔧 Please edit .env file and add your API keys")
    else:
        # Create basic .env file
        env_content = """# LLM API Keys (choose your preferred provider)
OPENAI_API_KEY=your_openai_api_key_here
GOOGLE_API_KEY=your_google_gemini_api_key_here

# Web Search API Keys  
GOOGLE_SEARCH_API_KEY=your_google_custom_search_api_key_here
GOOGLE_SEARCH_ENGINE_ID=your_custom_search_engine_id_here
SERPER_API_KEY=your_serper_api_key_here
"""
        with open('.env', 'w') as f:
            f.write(env_content)
        print("✅ Created .env file")
        print("🔧 Please edit .env file and add your API keys")

def check_dependencies():
    """Check if required dependencies are installed."""
    
    required_packages = [
        'python-dotenv',
        'requests', 
        'openai',
        'google-generativeai'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            missing_packages.append(package)
            print(f"❌ {package}")
    
    if missing_packages:
        print(f"\n📦 Missing packages: {', '.join(missing_packages)}")
        print(f"Run: pip install {' '.join(missing_packages)}")
        return False
    
    return True

def main():
    """Main setup function."""
    
    print("🤖 LLM Agent - Setup")
    print("=" * 40)
    
    print("\n📁 Creating project structure...")
    
    # Create directories if they don't exist
    directories = ['src', 'src/llm', 'src/tools', 'src/agent', 'logs', 'data']
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f"✅ Created directory: {directory}")
        else:
            print(f"✅ Directory exists: {directory}")
    
    print("\n🔑 Setting up environment file...")
    create_env_file()
    
    print("\n📦 Checking dependencies...")
    deps_ok = check_dependencies()
    
    if deps_ok:
        print("\n🎉 Setup completed successfully!")
        print("\nNext steps:")
        print("1. Edit .env file with your API keys")
        print("2. Run: python test_llm_integration.py")
    else:
        print("\n⚠️  Please install missing dependencies first")

if __name__ == "__main__":
    main()


