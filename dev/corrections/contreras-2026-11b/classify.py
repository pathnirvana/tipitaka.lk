"""Decide each item from the scan readings: auto (apply), review (Dilhani decides). Elsewhere-occurrences whose print
differs from the text become their own entries. -> decided.json"""
import json, re

A = json.load(open('analysis.json'))
R = {}
for f in ('readings.jsonl', 'readings2.jsonl'):
    try:
        for l in open(f):
            if l.strip():
                d = json.loads(l); R[d['tid']] = d
    except FileNotFoundError:
        pass
T = {t['tid']: t for t in json.load(open('tasks.json'))}
try:
    for t in json.load(open('tasks2.json')):
        T[t['tid']] = t
except FileNotFoundError:
    pass

# item -> (category, target core reading or None for the claim, reason)
P = 'print'
AUTO_CLAIM = 'The print agrees with the email.'
AUTO_PRINT = 'The print differs from the email; the printed reading is applied.'
D = {
    '1': ('review', None, 'The print has නත්ථුකරණී’’ න්ති. with long ණී, as the text does (with a space before න්ති). CST reads නත්ථුකරණින්ති. Recommend keeping the text.'),
    '5': ('review', 'අරියා', 'The text has lost a letter (රියා). The print has ආරියා, itself a misprint; the same phrase earlier in the paragraph and CST read අරියා. Recommend අරියා.'),
    '6': ('review', None, 'The print has කරෙන්ති:, as the text does. CST reads කාරෙන්ති. Recommend keeping the text.'),
    '7a': ('review', None, 'The print has පටිනිසග්ගං (one ස), as the text does; the paragraph’s first line has පටිනිස්සග්ගං. CST reads පටිනිස්සග්ගං. The email’s පාටි- is not printed anywhere.'),
    '7b': ('review', 'පටිනිස්සජ්ජයතො', 'The print has පටිනිස්සජයතො (double ස, single ජ); the text has පටිනිසජ්ජයතො. The paragraph’s first line prints පටිනිස්සජ්ජයතො. Recommend පටිනිස්සජ්ජයතො, as in the first line.'),
    '8': ('review', None, 'The print has කුක්කුටසම්පාතිකා, as the text does, here and in DN 3. The email’s සංපාතිකා is only CST’s spelling. Recommend keeping the text.'),
    '9': ('review', None, 'The print has රාජූහි with a clear long ū, as the text does. The form occurs 28 times in BJT; රාජුහි never. Recommend keeping the text.'),
    '11': ('review', None, 'The print has ව්‍යග්ඝපජ්ජ, as the text does (42 times in BJT). The email’s ව්‍යගඝපජ්ජ is a misreading. Recommend keeping the text.'),
    '12': ('review', None, 'The print has ව්‍යග්ඝපජ්ජ, as the text does (42 times in BJT). The email’s ව්‍යගඝපජ්ජ is a misreading. Recommend keeping the text.'),
    '13': ('review', None, 'The print appears to have කිඤ්චී with long ī (moderate confidence: small type), as the text does. In verse the long vowel can be metrical. Recommend keeping the text.'),
    '15a': ('auto', 'තාදිසී', 'The print has one word තාදිසී (CST the same); the text splits it and has the vowel lengths swapped.'),
    '15b': ('auto', 'කයාක්කයං', 'The print has no bracket before the word.'),
    '17': ('review', None, 'The print appears to have මඤ්ඤන්තූ with long ū (moderate confidence: faint), as the text does. CST reads මඤ්ඤන්තු. Also: the word before is printed කතං where the text has කත.'),
    '19': ('auto', 'වන්තදොසං', 'The print has වන්තදොසං with no comma after it.'),
    '29': ('review', None, 'The print has හන්දා (this typeface’s දා, with the curled tail), as the text does. CST has හන්දාවුසො. Recommend keeping the text.'),
    '33': ('auto', P, 'The print has හත්ථීහි (as at p. 208), not the email’s හත්ථිනීහි; CST also reads හත්ථීහි. The printed reading is applied.'),
    '45': ('review', None, 'The print appears to have a short මි (fairly confident, light print); the text has long මී. Everywhere else in BJT (11 places, all checked on the scans) the print has the long ී, and CST’s note gives අයමහමස්මීති for the Sinhalese editions. Recommend keeping the text.'),
    '50': ('review', None, 'Unclear in print: the vowel on ම may be long. The rest of the word is as the text has it (වීතථ…). CST reads විතථමිදන්ති.'),
    '53': ('review', None, 'The print has සබ්බාභිභූං with long ū, as the text does. CST reads සබ්බාභිභුං. Recommend keeping the text.'),
    '54': ('review', None, 'Unclear in print: the vowel on ච looks more like long ී than the short ි of කිඤ්චි in v. 226 on the same page. CST reads කිඤ්චි.'),
    '57': ('auto', 'බ්රූහයං', AUTO_CLAIM),
    '58': ('review', 'සන්තිසොරච්චසමාධිසණ්ඨිතා', 'The print has සන්තීසොරච්චසමාධිසණ්ඨිතා (න්ත and සමාධි clear; the ī on ති only apparently long). CST reads සන්තිසොරච්චසමාධිසණ්ඨිතා. Recommend සන්තිසොරච්චසමාධිසණ්ඨිතා.'),
    '59': ('review', None, 'The print has අක්කූට්ඨොපි with long ū, as the text does. CST reads අක්කුට්ඨොපි. The email’s අකකුට්ඨොපි is not printed.'),
    '72': ('auto', 'උභන්තමභිඤ්ඤාය', 'The print has උභන්තමභිඤ්ඤාය as one word with a plain ම (CST the same); the email splits it.'),
    '74': ('auto', 'පඤ්හානන්තකරො', 'The print has පඤ්හානන්තකරො (CST the same), not the email’s පඤ්චානන්තකාරො. The printed reading is applied.'),
    '78': ('review', None, 'Unclear in print: හ and භ are hard to tell apart in this typeface; the letter looks most like the හ in පහාරං on the next line. CST reads පරිභාසතෙ.'),
    '90': ('review', None, 'The print has අනවහිතො, as the text does; footnote 5 gives අනබ්භිතො. CST reads අනව්හිතො. Recommend keeping the text.'),
    '94': ('review', 'සන්නිභො', 'Unclear in print: හ or භ (the reader leans to භ). CST reads සන්නිභො.'),
    '96': ('auto', 'ඔක්කන්තන්ති', 'The print sets ඔකකනත’නති without conjunct marks, i.e. ඔක්කන්තන්ති (CST the same); the text’s ඔක්කනතන්ති has the letters out of order. Both lines of the verse.'),
    '98': ('review', None, 'The print appears to have ම්භ, as the text does (leaning; ම්භ and ම්හ are close in this typeface). CST reads අකරිම්හ.'),
    '100': ('review', None, 'The print has ඛ්‍යම්හං (the small loop of ඛ), as the text does. CST reads බ්‍යම්හං.'),
    '101': ('review', None, 'The print has මීළහං with no visible hal, as the text does (also in v. 459). CST reads මීළ්හං.'),
    '103': ('review', None, 'The print has ගාළහිතො with no visible hal, as the text does, and no comma after footnote mark 3. CST reads ගාළ්හිතො.'),
    '104': ('review', None, 'The print has විහරතී’’ ති. with a space before ති; the reader could not be sure of the vowel on ති. CST reads විහරතීති.'),
    '113': ('auto', 'සුද්ධිමකෙවලී', 'The print has සුද්ධිමකෙවලී with ල (CST the same), not the email’s ළ. The printed reading is applied.'),
    '119': ('review', None, 'The print has නීයන්තිං, as the text does. CST reads නිය්‍යන්තිං.'),
    '125': ('review', None, 'The print has හීතා., as the text does, probably a misprint (for හිතා, as CST has).'),
}
PUNCT_OVERRIDE = {'16': 'ඉස්සරියං', '23': 'සුතං:', '24': 'දුක්ඛං', '26': 'අසොකං', '28': 'සුතං:', '30': 'සුතං:', '48': 'චපරං'}
LOW = {'62': 'fairly but not fully certain (හ/භ)', '64': 'moderate confidence', '82': 'moderate confidence (ම්හ/ම්භ)', '83': 'moderate confidence (ම්හ/ම්භ)',
       '84': 'moderate confidence (ම්හ/ම්භ)', '115': 'moderate confidence', '124': 'moderate confidence'}
# elsewhere occurrences: tid -> (category, target or None = same as the item, reason)
E = {
    't159': ('auto', 'කිඤ්චි', 'The print has කිඤ්චි with short i here (prose, “yaṃ kiñci’ ti”).'),
    't160': ('review', 'කිඤ්චි', 'The print appears to have කිඤ්චි with short i (moderate confidence: worn print); the text has කිඤ්චී.'),
    't161': ('review', 'තිරොකුඩ්ඩෙසු', 'The print appears to have තිරොකුඩ්ඩෙසු (both letters plain ඩ), the reading applied at kn-khp-7; the text has ඩ්ඪ.'),
    't165': ('review', None, 'Unclear in print: ථි or ථී cannot be told apart at this resolution.'),
    't166': ('review', None, 'Unclear in print: ථි or ථී cannot be told apart at this resolution.'),
    't167': ('auto', 'හත්ථීහි', 'The print has හත්ථීහි here too.'),
    't168': ('auto', 'හත්ථීහි', 'The print has හත්ථීහි here too.'),
    't174': ('review', None, 'The print has සප්පටි-/හාරියාහං භික්ඛවෙ ධම්මං දෙසෙමි නො අප්පටිහාරියං. Our text seems to lack part of this. Check the passage.'),
    't176': ('review', 'සප්පාටිහාරියං', 'The reader matched this to the text but noted the occurrence later in §63 is printed සප්පාටිහාරියං. Check on the scan.'),
    't177': ('auto', 'සප්පාටිහාරියං', 'The print has සප්පාටිහාරියං (clear ා) here too.'),
    't178': ('auto', 'හත්ථී’ති.', 'The print has හත්ථී’ති. here too.'), 't179': ('auto', 'හත්ථී’ති.', 'The print has හත්ථී’ති. here too.'),
    't180': ('auto', 'හත්ථී’ති.', 'The print has හත්ථී’ති. here too.'), 't181': ('auto', 'හත්ථී’ති.', 'The print has හත්ථී’ති. here too.'),
    't193': ('auto', 'ච පරං', 'The print has ච පරං (two words, with ං) here.'),
    't194': ('auto', 'පුට්ඨො', 'The print has පුට්ඨො here too.'), 't195': ('auto', 'පුට්ඨො', 'The print has පුට්ඨො here too.'),
    't201': ('review', 'බ්රූමි.', 'The print appears to have බ්‍රූමි. with short i (moderate confidence). The reader also saw අහම්පි in the printed passage, which the text lacks.'),
    't203': ('auto', 'බ්රූමි', 'The print has බ්‍රූමි with short i here (clear).'),
}
SIDE = [  # things the readers noticed next to the reported words
    ('17', 'කත', 'කතං', 'The word before මඤ්ඤන්තූ is printed කතං; the text has කත.'),
    ('15a', 'වණිජ්ජා', 'වාණිජ්ජා', 'The word before තාදිසී is printed වාණිජ්ජා; the text has වණිජ්ජා.'),
    ('122', 'ජානසාසනෙ', 'ජිනසාසනෙ', 'The same verse prints ජිනසාසනෙ; the text has ජානසාසනෙ (CST: ජිනසාසනෙ).'),
    ('127', 'පටිභානෙ', 'පටිභාණෙ', 'The next word is printed පටිභාණෙ; the text has පටිභානෙ.'),
    ('43', 'ජච්චන්ධා', 'ජච්චන්ධා,', 'In three of the nine lines (soṇḍaṃ, kāyaṃ, pādaṃ) the print has a comma after ජච්චන්ධා that the text lacks.'),
]
json.dump(dict(D=D, PUNCT=PUNCT_OVERRIDE, LOW=LOW, E=E, SIDE=SIDE), open('decisions-src.json', 'w'), ensure_ascii=False, indent=1)
