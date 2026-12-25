from synthetic import recognize

from heyskydive.speech import PHRASES

scores = recognize(PHRASES[0])
print("Recognition scores:", scores)
raise SystemExit(0 if any(score >= 0 for score in scores) else 1)
