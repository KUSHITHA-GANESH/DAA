/**
 * Voice Narration Engine using Web Speech API
 * Acts as a smart tutor and game announcer.
 */

const VoiceEngine = (() => {
  const synth = window.speechSynthesis;
  let voices = [];
  let enabled = false;
  let speed = 1.0;
  let selectedVoiceURI = '';

  let lastNarratedType = null;
  let lastNarrateTime = 0;

  function init() {
    const populateVoices = () => {
      voices = synth.getVoices();
      const select = document.getElementById('voice-select');
      if (!select) return;
      
      const prevVal = select.value;
      select.innerHTML = '';
      
      voices.forEach(v => {
        // Filter out non-English to keep it clean, though native is fine too
        if (v.lang.startsWith('en')) {
          const opt = document.createElement('option');
          opt.value = v.voiceURI;
          opt.textContent = `${v.name} (${v.lang})`;
          select.appendChild(opt);
        }
      });

      if (voices.length === 0) return;

      // Try to select a good default voice
      if (prevVal && voices.find(v => v.voiceURI === prevVal)) {
        select.value = prevVal;
        selectedVoiceURI = prevVal;
      } else {
        const defaultVoice = voices.find(v => 
          v.name.includes('Google US English') || 
          v.name.includes('Samantha') || 
          v.default
        ) || voices.find(v => v.lang.startsWith('en'));
        
        if (defaultVoice) {
          select.value = defaultVoice.voiceURI;
          selectedVoiceURI = defaultVoice.voiceURI;
        }
      }
    };

    populateVoices();
    if (speechSynthesis.onvoiceschanged !== undefined) {
      speechSynthesis.onvoiceschanged = populateVoices;
    }
  }

  function setEnabled(val) {
    enabled = val;
    if (!enabled) synth.cancel();
  }

  function setSpeed(val) {
    speed = parseFloat(val);
  }

  function setVoice(uri) {
    selectedVoiceURI = uri;
  }

  function speak(text, force = false, interrupt = true) {
    if (!enabled) return;
    if (interrupt) synth.cancel(); // Stop current speech to sync with new step

    const msg = new SpeechSynthesisUtterance(text);
    msg.rate = speed;
    msg.pitch = 1.0;
    
    if (selectedVoiceURI) {
      const voice = voices.find(v => v.voiceURI === selectedVoiceURI);
      if (voice) msg.voice = voice;
    }
    
    synth.speak(msg);
  }

  function narrateStep(step, mode) {
    if (!enabled || !step) return;

    const now = Date.now();
    const type = step.type;

    // Challenge/Time Attack logic (keep quiet to let user focus, only speak completions)
    if (['challenge', 'time_attack'].includes(mode)) {
      if (type === 'complete') speak("Sorting complete! Outstanding work.");
      return; 
    }

    // Learn Mode / Puzzle Mode Tutor Logic
    if (type === 'init') {
      speak("Let's begin. " + step.explanation.split('.')[0]); 
    } else if (type === 'complete') {
      speak("And we are done! The array is fully sorted.");
    } else if (type === 'swap') {
      speak("Swapping those two elements.");
      lastNarratedType = type;
      lastNarrateTime = now;
    } else if (type === 'compare') {
      // Throttle repetitive comparisons
      if (lastNarratedType !== 'compare' || (now - lastNarrateTime > 3500)) {
        if (step.explanation.includes('swap is needed')) {
          speak("Notice the larger value is on the left. A swap is needed.");
        } else if (step.explanation.includes('new minimum')) {
          speak("We found a smaller element, it's the new minimum.");
        } else if (step.explanation.includes('already in order')) {
          speak("They are already in order, no swap needed.");
        } else {
          speak("Comparing the selected elements.");
        }
        lastNarratedType = type;
        lastNarrateTime = now;
      }
    } else if (type === 'insert') {
      speak("Inserting the element into its sorted position.");
      lastNarratedType = type;
      lastNarrateTime = now;
    } else if (type === 'place') {
      if (now - lastNarrateTime > 3000) {
        speak("Placing element during merge.");
        lastNarratedType = type;
        lastNarrateTime = now;
      }
    } else if (type === 'pivot_select') {
      speak("Selecting the pivot element for partitioning.");
      lastNarratedType = type;
      lastNarrateTime = now;
    } else if (type === 'new_minimum') {
      speak("Marking the new minimum.");
      lastNarratedType = type;
      lastNarrateTime = now;
    }
  }

  function narrateFeedback(type) {
    if (!enabled) return;
    
    const feedbacks = {
      correct: [
        "Nice! That's the correct move.",
        "Good job!",
        "Spot on!",
        "Exactly right.",
        "Perfect."
      ],
      wrong: [
        "Not quite. Think about which number is bigger.",
        "Oops, try again. Let's look closer.",
        "Incorrect move. Check the hint if you need help."
      ],
      timeout: [
        "Time is running out!",
        "Time's up!"
      ],
      hint: [
        "Here is a hint to help you out.",
        "Let me give you a clue."
      ]
    };
    
    const list = feedbacks[type];
    if (list) {
      const msg = list[Math.floor(Math.random() * list.length)];
      speak(msg, true, true);
    }
  }

  return { 
    init, 
    setEnabled, 
    setSpeed, 
    setVoice, 
    narrateStep, 
    narrateFeedback, 
    speak 
  };
})();
