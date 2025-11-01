"""Utility to clean all emojis from the application."""

import re

def clean_emojis_from_file(file_path: str) -> None:
    """Remove all emojis from a file."""
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Define emoji replacements
    emoji_replacements = {
        # Headers and titles
        '🚀 Enhanced LLM Agent': 'Enhanced LLM Agent',
        '💬 Intelligent Chat': 'Intelligent Chat',
        '🔄 Advanced Workflows': 'Advanced Workflows',
        '📊 Simple Analytics': 'Simple Analytics',
        '📊 Analytics & Statistics': 'Analytics & Statistics',
        '📊 Analysis Results': 'Analysis Results',
        '📊 Data Analysis Workflow': 'Data Analysis Workflow',
        '📊 Quick Stats': 'Quick Stats',
        '📊 Data Patterns': 'Data Patterns',
        '📊 Search Analysis Results': 'Search Analysis Results',
        
        # Workflow sections
        '🔍 Search & Analysis Workflow': 'Search & Analysis Workflow',
        '🔍 Search Results': 'Search Results',
        '🔍 Key Findings': 'Key Findings',
        '🔍 Quick Test': 'Quick Test',
        '🌐 Web Scraping Workflow': 'Web Scraping Workflow',
        '🌐 Browser Automation Workflow': 'Browser Automation Workflow',
        '🌐 Scraping Results': 'Scraping Results',
        '🌐 Browser Automation Results': 'Browser Automation Results',
        
        # Content sections
        '📄 Extracted Content': 'Extracted Content',
        '📋 Analysis Summary': 'Analysis Summary',
        '📋 Recommendations': 'Recommendations',
        '📋 Recent Workflows': 'Recent Workflows',
        '📈 Data Visualization': 'Data Visualization',
        '📈 Trend Analysis': 'Trend Analysis',
        '📈 Workflow Analytics': 'Workflow Analytics',
        '💡 Key Insights': 'Key Insights',
        '💡 Research Insights': 'Research Insights',
        
        # Buttons
        '🚀 Run Search Analysis': 'Run Search Analysis',
        '🌐 Run Web Scraping': 'Run Web Scraping',
        '🌐 Run Browser Automation': 'Run Browser Automation',
        '📊 Run Data Analysis': 'Run Data Analysis',
        '🧪 Test Extraction': 'Test Extraction',
        '🗑️ Clear Workflow History': 'Clear Workflow History',
        
        # Status messages
        '✅ Enhanced Agent Active': 'Enhanced Agent Active',
        '✅ Basic Agent Active': 'Basic Agent Active',
        '⚠️ Agent Not Initialized': 'Agent Not Initialized',
        '✅ Search workflow completed': 'Search workflow completed',
        '✅ Browser automation completed': 'Browser automation completed',
        '✅ Research workflow completed': 'Research workflow completed',
        '✅ Analysis workflow completed!': 'Analysis workflow completed!',
        '✅ Web scraping workflow completed!': 'Web scraping workflow completed!',
        
        # Error messages
        '❌ Search failed - cannot proceed with analysis': 'Search failed - cannot proceed with analysis',
        '❌ Agent not initialized': 'Agent not initialized',
        '❌ Workflow failed': 'Workflow failed',
        
        # Spinners
        '🤖 Processing your request...': 'Processing your request...',
        '🔄 Executing search workflow...': 'Executing search workflow...',
        '🌐 Executing browser automation...': 'Executing browser automation...',
        
        # Warnings and info
        '⚠️ Low content extracted': 'Low content extracted',
        '💡 **Suggestions:**': '**Suggestions:**',
        
        # Tab names
        '"🔍 Search Analysis"': '"Search Analysis"',
        '"🌐 Web Scraping"': '"Web Scraping"',
        '"📊 Data Analysis"': '"Data Analysis"',
    }
    
    # Apply replacements
    for emoji_text, clean_text in emoji_replacements.items():
        content = content.replace(emoji_text, clean_text)
    
    # Remove any remaining standalone emojis
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"  # emoticons
        "\U0001F300-\U0001F5FF"  # symbols & pictographs
        "\U0001F680-\U0001F6FF"  # transport & map symbols
        "\U0001F1E0-\U0001F1FF"  # flags (iOS)
        "\U00002702-\U000027B0"
        "\U000024C2-\U0001F251"
        "]+", flags=re.UNICODE
    )
    
    content = emoji_pattern.sub('', content)
    
    # Clean up any double spaces left by emoji removal
    content = re.sub(r'\s+', ' ', content)
    content = re.sub(r'\n\s*\n\s*\n', '\n\n', content)
    
    # Write back to file
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"Cleaned emojis from {file_path}")

if __name__ == "__main__":
    clean_emojis_from_file("app_enhanced.py")