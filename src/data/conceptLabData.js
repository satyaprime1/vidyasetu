export const EXPERIMENTS = [
  {
    id: 'exp-fractions',
    category: 'Mathematics',
    categoryTe: 'గణితం',
    title: 'Fractions Lab',
    titleTe: 'భిన్నాల ప్రయోగశాల',
    difficulty: 'Beginner',
    duration: '10 mins',
    xpReward: 40,
    summaryEn:
      'Click pizza slices directly, adjust denominator (2–12), and compare selected vs remaining fractions.',
    summaryTe:
      'పిజ్జా ముక్కలపై నేరుగా క్లిక్ చేసి, హారం (2–12) మారుస్తూ ఎంచుకున్న మరియు మిగిలిన భిన్నాలను చూడండి.',
    instructionsEn:
      'Click any slice on the pizza or use the Numerator and Denominator (2–12) controls on the right. Watch Selected Fraction, Remaining Fraction, Percentage, and Decimal update together.',
    instructionsTe:
      'పిజ్జాపై ఏదైనా ముక్కను క్లిక్ చేయండి లేదా కుడి వైపు ఉన్న లవం మరియు హారం (2–12) నియంత్రణలను వాడండి. ఎంచుకున్న భిన్నం, మిగిలిన భిన్నం మరియు శాతం వెంటనే మారడం చూడండి.',
    objectivesEn: [
      'Understand numerator (selected parts) and denominator (2–12 equal parts).',
      'Compare selected fraction with remaining fraction (sum = 1 whole).',
      'Convert fractions to percentages and decimals.',
    ],
    objectivesTe: [
      'లవం (ఎంచుకున్న భాగాలు) మరియు హారం (2–12 సమాన భాగాలు) అర్థం చేసుకోవడం.',
      'ఎంచుకున్న భిన్నం మరియు మిగిలిన భిన్నం మొత్తం 1 అవుతుందని చూడటం.',
      'భిన్నాలను శాతాలు మరియు దశాంశాలుగా మార్చడం.',
    ],
    explanationEn:
      'A fraction a/b represents a equal parts out of b total parts. The remaining fraction is (b − a)/b, and together a/b + (b − a)/b = 1 (100%).',
    explanationTe:
      'a/b భిన్నం మొత్తం b సమాన భాగాలలో a భాగాలను చూపిస్తుంది. మిగిలిన భిన్నం (b − a)/b అవుతుంది. రెండింటి మొత్తం ఎల్లప్పుడూ 1 (100%).',
    challenges: [
      {
        id: 'fc1',
        questionEn: 'If you select 3 out of 8 slices, what is the remaining fraction?',
        questionTe: '8 ముక్కలలో 3 ఎంచుకుంటే, మిగిలిన భిన్నం ఎంత?',
        options: ['3/8', '5/8', '3/5', '8/5'],
        correctIndex: 1,
        explanationEn: '8 − 3 = 5 remaining slices out of 8, which is 5/8.',
        explanationTe: '8 − 3 = 5 ముక్కలు మిగులుతాయి, అంటే 5/8.',
      },
      {
        id: 'fc2',
        questionEn: 'Which fraction is equal to 50% (0.50)?',
        questionTe: 'కింది వాటిలో 50% (0.50) కు సమానమైన భిన్నం ఏది?',
        options: ['2/6', '3/8', '6/12', '4/10'],
        correctIndex: 2,
        explanationEn: '6/12 simplifies to 1/2, which is 50% or 0.50.',
        explanationTe: '6/12 అంటే సగం (1/2), ఇది 50% కు సమానం.',
      },
      {
        id: 'fc3',
        questionEn: 'When numerator equals denominator (e.g., 8/8), what is the percentage?',
        questionTe: 'లవం మరియు హారం సమానమైనప్పుడు (ఉదా: 8/8), శాతం ఎంత?',
        options: ['50%', '75%', '100%', '120%'],
        correctIndex: 2,
        explanationEn: 'Selecting all equal parts makes 1 whole = 100%.',
        explanationTe: 'అన్ని భాగాలను ఎంచుకుంటే 1 పూర్ణాంకం = 100% అవుతుంది.',
      },
    ],
  },
  {
    id: 'exp-algebra-balance',
    category: 'Mathematics',
    categoryTe: 'గణితం',
    title: 'Algebra Balance Lab',
    titleTe: 'బీజగణిత త్రాసు ప్రయోగశాల',
    difficulty: 'Intermediate',
    duration: '12 mins',
    xpReward: 50,
    summaryEn:
      'Perform operations on both sides of a live balance beam to isolate x and preserve equality.',
    summaryTe:
      'సమీకరణం ఇరువైపులా ఒకే గణిత ప్రక్రియ చేస్తూ x విలువను కనుగొనండి.',
    instructionsEn:
      'Use the "+1 / −1 on Both Sides" and "Divide Both Sides" controls to isolate x on the left pan while keeping the scale balanced. Watch the step-by-step solver log!',
    instructionsTe:
      'త్రాసు సమతుల్యంగా ఉంచుతూ x ను వేరు చేయడానికి "ఇరువైపులా +1 / −1" మరియు "భాగించండి" బటన్లను ఉపయోగించండి.',
    objectivesEn: [
      'See visually why doing the same operation on both sides preserves equality.',
      'Solve equations of the form ax + b = c step by step.',
    ],
    objectivesTe: [
      'ఇరువైపులా ఒకే ప్రక్రియ చేయడం వల్ల సమీకరణం ఎందుకు మారదో చూడటం.',
      'ax + b = c సమీకరణాలను దశలవారీగా సాధించడం.',
    ],
    explanationEn:
      'An equation stays balanced like a weighing scale when you add, subtract, multiply, or divide BOTH sides by the same non-zero number.',
    explanationTe:
      'త్రాసు లాగే, సమీకరణంలో ఇరువైపులా ఒకే సంఖ్యను కూడినా, తీసివేసినా లేదా భాగించినా సమానత్వం అలాగే ఉంటుంది.',
    challenges: [
      {
        id: 'ac1',
        questionEn: 'In 2x + 4 = 12, what should you do to BOTH sides first to isolate 2x?',
        questionTe: '2x + 4 = 12 లో 2x ను వేరు చేయడానికి మొదట ఇరువైపులా ఏం చేయాలి?',
        options: ['Add 4', 'Subtract 4', 'Divide by 4', 'Multiply by 2'],
        correctIndex: 1,
        explanationEn: 'Subtracting 4 from both sides cancels +4 on the left: 2x = 8.',
        explanationTe: 'ఇరువైపులా 4 తీసివేస్తే +4 తొలగిపోయి 2x = 8 వస్తుంది.',
      },
      {
        id: 'ac2',
        questionEn: 'After getting 2x = 8, what operation gives x = 4?',
        questionTe: '2x = 8 వచ్చిన తర్వాత, x = 4 పొందడానికి ఏం చేయాలి?',
        options: ['Subtract 2', 'Add 2', 'Divide both sides by 2', 'Multiply by 2'],
        correctIndex: 2,
        explanationEn: 'Dividing both sides by 2 gives x = 4.',
        explanationTe: 'ఇరువైపులా 2 తో భాగిస్తే x = 4 వస్తుంది.',
      },
      {
        id: 'ac3',
        questionEn: 'If LHS = 10 and RHS = 10, and you add 3 ONLY to LHS, what happens?',
        questionTe: 'LHS = 10, RHS = 10 ఉన్నప్పుడు, కేవలం LHS కు మాత్రమే 3 కలిపితే ఏమవుతుంది?',
        options: ['Scale stays balanced', 'Scale tilts toward LHS', 'Scale tilts toward RHS', 'x becomes 0'],
        correctIndex: 1,
        explanationEn: 'LHS becomes 13 while RHS stays 10, so the scale tilts toward LHS!',
        explanationTe: 'LHS 13 అవుతుంది, RHS 10 గానే ఉంటుంది, కాబట్టి త్రాసు LHS వైపు వంగుతుంది.',
      },
    ],
  },
  {
    id: 'exp-force-motion',
    category: 'Science',
    categoryTe: 'సైన్స్',
    title: 'Force & Motion Lab',
    titleTe: 'బలం & చలన ప్రయోగశాల',
    difficulty: 'Beginner',
    duration: '12 mins',
    xpReward: 50,
    summaryEn:
      'Real-time physics playground with force arrows, velocity gauge, friction surfaces, and Start/Pause/Reset.',
    summaryTe:
      'బలం బాణాలు, వేగం మీటర్, ఘర్షణ ఉపరితలాలు మరియు Start/Pause నియంత్రణలతో ఫిజిక్స్ ప్రయోగశాల.',
    instructionsEn:
      'Set Applied Force (N), Mass (kg), and Surface Friction. Press Start to watch real-time motion, force arrows, velocity (m/s), and acceleration (m/s²).',
    instructionsTe:
      'బలం (N), ద్రవ్యరాశి (kg) మరియు ఉపరితలాన్ని ఎంచుకుని Start నొక్కండి. వేగం మరియు త్వరణం ఎలా మారతాయో చూడండి.',
    objectivesEn: [
      'Observe force arrows: Applied Force vs Friction Force = Net Force.',
      'Verify Newton’s Second Law: Acceleration = Net Force ÷ Mass.',
    ],
    objectivesTe: [
      'ప్రయోగించిన బలం, ఘర్షణ బలం మరియు నికర బలం బాణాలను గమనించడం.',
      'త్వరణం = నికర బలం ÷ ద్రవ్యరాశి సూత్రాన్ని పరీక్షించడం.',
    ],
    explanationEn:
      'When Applied Force exceeds Friction, Net Force > 0 and the block accelerates (velocity increases). Higher mass means smaller acceleration for the same force.',
    explanationTe:
      'ప్రయోగించిన బలం ఘర్షణ కంటే ఎక్కువగా ఉంటే వస్తువు త్వరణంతో కదులుతుంది. ద్రవ్యరాశి ఎక్కువైతే త్వరణం తగ్గుతుంది.',
    challenges: [
      {
        id: 'pmc1',
        questionEn: 'If Applied Force is 30 N and Friction is 0 N on a 5 kg block, what is acceleration?',
        questionTe: '5 kg వస్తువుపై 30 N బలం (0 N ఘర్షణ) ప్రయోగిస్తే త్వరణం ఎంత?',
        options: ['3 m/s²', '5 m/s²', '6 m/s²', '25 m/s²'],
        correctIndex: 2,
        explanationEn: 'a = Net Force / Mass = 30 / 5 = 6 m/s².',
        explanationTe: 'a = 30 ÷ 5 = 6 m/s².',
      },
      {
        id: 'pmc2',
        questionEn: 'On Rough Wood (15 N friction), if you apply only 10 N, will the block move?',
        questionTe: 'చెక్క ఉపరితలంపై (15 N ఘర్షణ) 10 N బలం మాత్రమే ప్రయోగిస్తే వస్తువు కదులుతుందా?',
        options: ['Yes, very fast', 'No, Net Force is 0 N', 'Yes, backwards', 'Only if mass is 10 kg'],
        correctIndex: 1,
        explanationEn: 'Applied force (10 N) is less than max friction (15 N), so Net Force is 0 N.',
        explanationTe: '10 N బలం 15 N ఘర్షణను అధిగమించలేదు కాబట్టి కదలదు.',
      },
      {
        id: 'pmc3',
        questionEn: 'Keeping Force constant, what happens to acceleration if you double the mass?',
        questionTe: 'బలం స్థిరంగా ఉంచి ద్రవ్యరాశిని రెట్టింపు చేస్తే త్వరణం ఏమవుతుంది?',
        options: ['Doubles', 'Becomes half', 'Stays the same', 'Becomes zero'],
        correctIndex: 1,
        explanationEn: 'Since a = F / m, doubling mass halves the acceleration.',
        explanationTe: 'a = F / m కాబట్టి ద్రవ్యరాశి రెట్టింపైతే త్వరణం సగమవుతుంది.',
      },
    ],
  },
  {
    id: 'exp-electric-circuit',
    category: 'Science',
    categoryTe: 'సైన్స్',
    title: 'Electricity Lab',
    titleTe: 'విద్యుత్ వలయ ప్రయోగశాల',
    difficulty: 'Intermediate',
    duration: '10 mins',
    xpReward: 45,
    summaryEn:
      'Place components on an interactive circuit board, close the switch, and observe animated current flow & bulb brightness.',
    summaryTe:
      'సర్క్యూట్ బోర్డ్‌పై భాగాలను అమర్చి, స్విచ్ ఆన్ చేసి విద్యుత్ ప్రవాహాన్ని మరియు బల్బ్ ప్రకాశాన్ని చూడండి.',
    instructionsEn:
      'Click component slots on the circuit board (or controls on the right) to connect/remove Battery, Switch, Bulb, and Resistor. Observe current (A) and bulb brightness!',
    instructionsTe:
      'సర్క్యూట్ బోర్డ్‌పై బ్యాటరీ, స్విచ్, బల్బ్ మరియు నిరోధాన్ని కనెక్ట్ చేసి, విద్యుత్ ప్రవాహం (A) మరియు బల్బ్ ప్రకాశాన్ని గమనించండి.',
    objectivesEn: [
      'Detect when a circuit is complete (closed) vs incomplete (open).',
      'Calculate current using Ohm’s Law: Current (I) = Voltage (V) ÷ Resistance (R).',
    ],
    objectivesTe: [
      'మూసిన వలయం మరియు తెరిచిన వలయాన్ని గుర్తించడం.',
      'ఓమ్ నియమం: విద్యుత్ ప్రవాహం (I) = వోల్టేజ్ (V) ÷ నిరోధం (R) చూడటం.',
    ],
    explanationEn:
      'Current flows only when Battery, Bulb, and closed Switch form a complete loop. Increasing voltage increases current; adding a resistor reduces current and dims the bulb.',
    explanationTe:
      'బ్యాటరీ, బల్బ్ మరియు మూసిన స్విచ్ ఒక పూర్తి వలయాన్ని ఏర్పరిచినప్పుడే విద్యుత్ ప్రవహిస్తుంది.',
    challenges: [
      {
        id: 'ec1',
        questionEn: 'With a 6V battery and 3Ω bulb (no extra resistor), what is the current?',
        questionTe: '6V బ్యాటరీ మరియు 3Ω బల్బ్ ఉన్నప్పుడు విద్యుత్ ప్రవాహం ఎంత?',
        options: ['0.5 A', '1.0 A', '2.0 A', '9.0 A'],
        correctIndex: 2,
        explanationEn: 'I = V / R = 6V / 3Ω = 2.0 A.',
        explanationTe: 'I = V ÷ R = 6 ÷ 3 = 2.0 A.',
      },
      {
        id: 'ec2',
        questionEn: 'What happens to bulb brightness when you connect the extra +3Ω resistor?',
        questionTe: 'అదనపు +3Ω నిరోధాన్ని కలిపినప్పుడు బల్బ్ ప్రకాశం ఏమవుతుంది?',
        options: ['Becomes brighter', 'Dims because current decreases', 'Turns off completely', 'Voltage doubles'],
        correctIndex: 1,
        explanationEn: 'Higher total resistance (6Ω) lowers the current, making the bulb dimmer.',
        explanationTe: 'నిరోధం పెరగడం వల్ల విద్యుత్ ప్రవాహం తగ్గి బల్బ్ వెలుగు తగ్గుతుంది.',
      },
      {
        id: 'ec3',
        questionEn: 'If the switch is Open (OFF), why is Current = 0.00 A?',
        questionTe: 'స్విచ్ తెరిచి (OFF) ఉన్నప్పుడు విద్యుత్ ప్రవాహం 0.00 A ఎందుకు ఉంటుంది?',
        options: ['The loop is broken', 'Battery is 0V', 'Bulb is broken', 'Resistor blocks everything'],
        correctIndex: 0,
        explanationEn: 'An open switch creates an air gap, breaking the closed circuit path.',
        explanationTe: 'స్విచ్ తెరిచి ఉన్నప్పుడు వలయం తెగిపోతుంది కాబట్టి విద్యుత్ ప్రవహించదు.',
      },
    ],
  },
];

export const DAILY_CHALLENGE = {
  id: 'dc-1',
  xpReward: 50,
  subject: 'Mathematics',
  questionEn:
    'Daily Challenge: A rectangle has length 12 cm and perimeter 36 cm. What is its width?',
  questionTe:
    'నేటి సవాలు: ఒక దీర్ఘచతురస్రం పొడవు 12 సెం.మీ మరియు చుట్టుకొలత 36 సెం.మీ అయితే, దాని వెడల్పు ఎంత?',
  options: ['4 cm', '6 cm', '8 cm', '12 cm'],
  correctIndex: 1,
  explanationEn: 'Perimeter = 2(l + w) = 36 → l + w = 18 → 12 + w = 18 → w = 6 cm.',
  explanationTe: 'చుట్టుకొలత = 2(l + w) = 36 → 12 + w = 18 → w = 6 సెం.మీ.',
};

export const LEARNING_ROADMAP = [
  {
    id: 'r1',
    step: 1,
    title: 'Class 8 Foundations',
    titleTe: '8వ తరగతి మౌలిక అంశాలు',
    desc: 'Fractions, Forces & Grammar Basics',
    status: 'completed',
  },
  {
    id: 'r2',
    step: 2,
    title: 'Equations & Motion Lab',
    titleTe: 'సమీకరణాలు & చలన ప్రయోగశాల',
    desc: 'Algebra Balance & Newton’s Laws',
    status: 'current',
  },
  {
    id: 'r3',
    step: 3,
    title: 'Circuits & Mensuration',
    titleTe: 'విద్యుత్ వలయాలు & క్షేత్రమితి',
    desc: 'Electric Circuits & Polygons',
    status: 'upcoming',
  },
  {
    id: 'r4',
    step: 4,
    title: 'Class 8 Mastery Badge',
    titleTe: '8వ తరగతి మాస్టరీ బ్యాడ్జ్',
    desc: 'Complete 4 Concept Lab Experiments',
    status: 'upcoming',
  },
];
