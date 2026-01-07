"""
Test microphone audio capture and levels
"""
import speech_recognition as sr
import numpy as np

def test_microphone(mic_index=None):
    """Test microphone with detailed feedback"""
    r = sr.Recognizer()
    mic = sr.Microphone(device_index=mic_index) if mic_index is not None else sr.Microphone()
    
    print(f"Testing microphone (index={mic_index})...\n")
    
    try:
        with mic as source:
            print("📊 Adjusting for ambient noise...")
            r.adjust_for_ambient_noise(source, duration=2)
            print(f"   Energy threshold set to: {r.energy_threshold}")
            print(f"   Dynamic energy threshold: {r.dynamic_energy_threshold}\n")
            
            print("🎤 Please speak into the microphone for 5 seconds...")
            print("   (Say anything clearly)")
            
            # Capture audio with lower thresholds initially
            audio = r.listen(source, timeout=10, phrase_time_limit=5)
            
            print(f"\n✓ Audio captured!")
            print(f"   Audio length: {len(audio.frame_data)} bytes")
            print(f"   Audio duration: {len(audio.frame_data) / (audio.sample_rate * audio.sample_width):.2f} seconds")
            
            # Try to get audio levels
            try:
                audio_data = np.frombuffer(audio.frame_data, dtype=np.int16)
                rms = np.sqrt(np.mean(audio_data**2))
                peak = np.max(np.abs(audio_data))
                print(f"   RMS (volume level): {rms:.0f}")
                print(f"   Peak (max amplitude): {peak:.0f}")
            except Exception as e:
                print(f"   Could not analyze audio: {e}")
            
            print("\n🔍 Testing Google Speech Recognition...")
            try:
                text = r.recognize_google(audio, language="en-US")
                print(f"✓ SUCCESS! Recognized: '{text}'")
                return True
            except sr.UnknownValueError:
                print("❌ Google Speech Recognition could not understand the audio")
                print("   This usually means:")
                print("   - Audio quality is too poor")
                print("   - Background noise is too loud")
                print("   - Microphone is not capturing voice properly")
                return False
            except sr.RequestError as e:
                print(f"❌ Google API error: {e}")
                return False
                
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("MICROPHONE DIAGNOSTIC TOOL")
    print("=" * 60 + "\n")
    
    # List all microphones
    print("Available microphones:")
    for i, name in enumerate(sr.Microphone.list_microphone_names()):
        print(f"  {i}: {name}")
    print()
    
    # Test specific microphone or default
    import sys
    if len(sys.argv) > 1:
        mic_index = int(sys.argv[1])
        print(f"Testing microphone {mic_index}...\n")
        test_microphone(mic_index)
    else:
        print("Testing default microphone...\n")
        test_microphone(None)
