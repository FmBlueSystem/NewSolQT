#!/usr/bin/env python3
"""
Simple test of AI enrichment with minimal dependencies
"""

import os
import sys
from pathlib import Path

# Add src to path  
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_openai_genre():
    """Test OpenAI genre classification directly"""
    
    # Load environment
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ No OpenAI API key found")
        return
    
    print("✅ OpenAI API key loaded")
    
    # Test direct OpenAI call
    import openai
    client = openai.OpenAI(api_key=api_key)
    
    # Example track data
    track_data = {
        "title": "Fast Car",
        "artist": "Luke Combs", 
        "bpm": 100,
        "key": "12A",
        "energy": 4
    }
    
    print(f"\n🎵 Analyzing: {track_data['title']} by {track_data['artist']}")
    print(f"   BPM: {track_data['bpm']}")
    print(f"   Key: {track_data['key']}")
    print(f"   Energy: {track_data['energy']}/10")
    
    # Create prompt for genre classification
    prompt = f"""
    Analyze this music track and provide genre classification:
    
    Title: {track_data['title']}
    Artist: {track_data['artist']}
    BPM: {track_data['bpm']}
    Musical Key: {track_data['key']}
    Energy Level: {track_data['energy']}/10
    
    Based on these characteristics, determine:
    1. Primary genre
    2. Subgenre (be specific)
    3. Mood/atmosphere
    4. Era/time period
    5. Similar artists (3-5 examples)
    
    Respond in JSON format with keys: genre, subgenre, mood, era, similar_artists
    """
    
    print("\n🤖 Sending to OpenAI GPT-4...")
    
    try:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": "You are a music expert specializing in genre classification and music analysis."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=500
        )
        
        result = response.choices[0].message.content
        print("\n✅ AI Analysis Complete!")
        print("-" * 50)
        
        # Parse and display result
        import json
        try:
            data = json.loads(result)
            print(f"🎭 Genre: {data.get('genre', 'Unknown')}")
            print(f"📁 Subgenre: {data.get('subgenre', 'Unknown')}")
            print(f"💫 Mood: {data.get('mood', 'Unknown')}")
            print(f"📅 Era: {data.get('era', 'Unknown')}")
            print(f"🎤 Similar Artists: {', '.join(data.get('similar_artists', []))}")
        except:
            # If not JSON, just print raw response
            print(result)
            
        print("\n✨ Etapa 5 (AI Enrichment) está ACTIVA y funcionando!")
        
    except Exception as e:
        print(f"❌ Error calling OpenAI: {e}")

if __name__ == "__main__":
    test_openai_genre()