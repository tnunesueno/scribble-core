# Project brief: competition facts

Source: https://sewb.ece.gatech.edu/thread-challenge/ (checked Dec 2026; re-check for changes)

## Dates
- Registration: closed Dec 4, 2026 (we are registered)
- Final submission: March 26, 2027
- Demo Day: in person, April 2027 (date TBD)

## Project rules
- Feasible for a 2nd-year ECE student, minimal help from the Hive / Instructional Labs
- Clear connection to the chosen thread (Systems & Architecture)
- Commonly available parts
- Projects similar to course assignments are not accepted unless they add substantial new elements

## Submission
1. Thread Reflection Video (5 min): what the thread means to us, real-world relevance. No course numbers.
2. Project Demonstration Video (5 min)
3. User Guide: step-by-step instructions to recreate the project, with visuals
4. Summary Sheet (1-2 pages): problem, design approach, tools, thread connection, real-world impact

## Judging
- ECE faculty, staff, industry professionals
- Criteria: innovation, technical depth, documentation, presentation
- A structured rubric exists but is not public (TODO: ask Dr. Raju for it)
- Last year judges scored remotely from materials and videos before Demo Day
- Awards can be withheld if no entry meets the bar

## Prizes (split among team members)
- Best in Thread: $1,000
- Grand Prize: +$1,000 and a CREATE-X Golden Ticket
- Best Documentation: $500
- People's Choice: $500

## Our pitch
You draw something, and a neural net running on a chip we designed guesses what it is.
Thread story: why AI needs special hardware, and here's a small one we built.

## Scope
Keep:
- Drawing input (mouse)
- Small quantized CNN running on our MAC array
- Screen showing the drawing and the guess
- Optional: one dial for how many MAC units are active, with guess time on screen

Cut (deliberately; past winners were simple and coherent):
- Live CPU race (measure the CPU once for the video/summary instead)
- Precision switch
- Hardware visualization screen
- Leaderboard / timed game mode
- Guessing after every stroke (a "guess" button is fine)

## Where technical depth comes from
- How we designed the MAC array and why it's shaped that way
- Accuracy cost of quantizing to 8-bit (a number)
- Measurements: guess time vs. number of MAC units, and vs. a CPU
- A real problem we hit and how we fixed it
