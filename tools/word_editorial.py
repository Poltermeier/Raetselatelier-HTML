"""Editorial refinement of the German game vocabulary.

The pinned sources in third_party/NOTICE.md contain corpus fragments, English
words, proper names and spellings from before the 1996 reform. This module
removes them from the lists used for new puzzles. Removed entries are kept
under ``retired`` in ``german_words.json`` so that older seeds and saved games
keep reproducing the same board. Run this file after editing the lists below:

    python tools/word_editorial.py
"""
from pathlib import Path
import json

DATA = Path(__file__).resolve().parents[1] / "raetselkalender/data/german_words.json"

# Spellings from before the 1996 reform, e.g. mußte, bißchen.
OLD_SPELLINGS = frozenset("""
    abschluß angefaßt anlaß anschluß aufgepaßt beeinflußt beschloß bewußt bewußtlos bewußtsein bißchen
    blaß einfluß entschluß erfaßt erschoß faßt fluß gefaßt gehaßt geküßt gewiß gewißheit gewußt gräßlich
    haßt haßte hinterläßt häßlich häßliche häßlichen häßlicher kongreß küßchen laßt läßt mißbraucht
    mißtrauisch mißverstanden mißverständnis mußt mußte mußten müßt müßte müßten müßtest paßt paßwort
    prozeß schloß schluß schuß streß veranlaßt vergeßt vergiß vergißt verlaß verlaßt verläßt vermißt
    verpaßt wißt wußte wußten wußtest wüßte wüßten wüßtest
""".split())

# English and other foreign words that are not established German loanwords, and proper names.
FOREIGN_WORDS = frozenset("""
    abaddon aces acid acre acres actor actors acts adaptation adult adventure advertising aerobics
    agreement amber amer amigo amigos amin angie anise annual apis appetizer apricot aqua aquarius area
    ares aries army ascension association attitude audience augments avenue avis babe bacchus
    bachelorette backdoor badge bags baku balaton ballet bangui bard barr barre barret basement
    bastinado bastogne beach beam beauty bedeck beef beetle beijing belfort bell belt benefit benin
    bergamo bhutan biel bilge bitch blag blink bloch blockier blondie blowjob blowjobs board boards boaz
    bobcat boche bomb borg born bounce bowls boyfriend brasilia bratislava bravos brent bretagne bries
    brilliant broadcasting bros bubble bubbles bubs buddy buhl bullshit bumper bunny burner butch caesar
    cake call callas calls calumet camouflage cancer capitol captain captains caracas carina carmen cars
    case cassette castle castles celebrity ceres chairman championship channel checkers cherry chevrons
    cholesterol christmas christopher chunk cinderella cinema classic classics clouds cokes collection
    cologne colon comedian commander commercial compagnie connection connections consumer containment
    contest cooperative copy core corners corporal cotton cottons county courts coyote crackers crawler
    crayon crazy credit creepy crime crimes crowd cruise crystal cups cutters czernowitz dachshund daddy
    dads daily dancing dang daphne dash decker defibrillator degenerative dehydration deimos dement
    dementia demeter demoiselle demolition demosthenes department departments detonator dexter different
    digest digger diners dinners dionysos disc docs doha doll domaine dong dons doomsday drag dragon
    drifter drum drums duck dude duke dukes dune durban duster easy echelon eloquent elvis enigma
    equinox este exchange experience expression falkner family fashion fassbinder feelings ferro
    fiberglas fiedler figaro fighters file finis finishing firenze firm flame flick flies float flock
    floor floppy flores flux flywheel fontanelle force fork frames freetown freeze fuck fuzzy gaff
    galley gastroenteritis gemini gemma genes germ girl girls gitano gizmo gnome gobi goren gotcha gram
    gran grant grid grip guangzhou guidon gypsy hadji halo happen happens happy hark harness harvester
    head headline heads heap heavy hellas hellers hicks himalaya hinging hiss history hitman hock hoff
    holdings holler honest honey honk horne hottie hunt hunter imitate immortal impossible inner insert
    inside insight insubordination inter investigation irkutsk issue jams japs jesses joke jolly juice
    jump juniper juno justitia kampala kassa kate kathmandu kebabs kerb khartoum kier kigali kilimanjaro
    king kings kinshasa kirchner kitchener krauts kringle krupp kryptons kusch laboratory laibach lake
    lala lanyard lapp latina leads leaks learning lehr lemberg lerner leslie lets levis leyden
    liberation libra libreville lichen liken liquor ljubljana locations lock locus loki lorelei losers
    love lovers luger lumina luna lyra madison magnitude maid maiden mailer malawi malformation manor
    maputo maracaibo marin marks mayer membrane menagerie menopause mephistopheles mesmer message milf
    milk miller minerva mining minna mire misses mistress monrovia montevideo more moroni mortal
    motivator motown mouse move moves mumbai mutual myanmar nancy nates neck nestle nick nickels nigger
    nike noise none nonsense nosferatu octopus oculus odysseus olympias omnipotent opera oppenheimer
    orders ostler ottawa ouagadougou pace packet packs pair pali pangaea pard parker patten pelletier
    penalty peninsula penn perennial persephone persuasion petrograd phobos pick picker piece piers pimp
    piss place placement playa poem polaris poles poller poole pops poseidon potts prank press pretoria
    prob proper provo provost pull pummel puppet pussy quake queue quick quito rack racket rams range
    rapunzel registration regulator rene repo research return rhodes ribbon rick ripple ritz robot
    robots rocket rodriguez rollers rollo rolodex ross rudolph rural rusa rush sachs sale sales salute
    salvatore sander santiago sarge saxophonist scheherazade scimitar scorpio sellers send sense
    shanghai sheet sheets shift shit shoppe shorten siam sill simpsons singer sink sirs skates skull
    skype slick slipper slippers smut snare snickers snow soccer society sodium solis sore souls source
    species spider spill spirit spirits sprayer spread sprite squaw stem stengel ster steven stew
    stieglitz stimulator strobe sudetenland summit superbowl superior superman superstition sure
    surveyor suspension swastika sweetheart sweetie sync tale tallinn tanga tangerine taps target tass
    taurus teds telephone thanatos theme thermidor thing thread tide till time times tingle tippet tokyo
    tommy tony tores tort tory tougher towers toys trace trade trades traffic train translation
    translator transmitter trine trinket trivia tuck tune turkey turkmenistan tussis umber unit urgent
    vale value vanuatu varese ventures vernier vesta vibrations victoria viii virgo visit vivo vortex
    walker walking walks waller wallet want weekly well wests window winner wolfe xmas yeah zach zech
    zephyr zooms zygote
""".split())

# Corpus fragments, typos, contractions, proper names and vulgar terms without a place in game vocabulary.
NON_WORDS = frozenset("""
    addy adhs albus amazonien apollon arbe ardennen argonnen arschficken aufm avec baaz bataille becs
    beringmeer beringsee bien birma bistritz breitling brühl charlot coeur cvjm dagobert dalen degeto
    direx donk dorer dothraki effe ekuador eller familia foss fouchard färöer gangbang gant ganymed
    gardasee germania gerner gerättauchen gitte glick grande greve grosso haji halbwertzeit hauptstrasse
    hein helsingborg hephaistos heraklion herbie herkules hilo hottentotten inger isabell isch ische
    itaka itaker itzig iwan jangtse jangtsekiang karn kerak kerm khartum kinders kücken louboutin mang
    marianengraben mdma miao minga mitz moma morgendstern moskwa mossad murl möse omme pilar pohl
    polacke ponte prengel proktor rodrigues russki sacha sagi sanaa schh schhh schnatz schneeberger
    schulze schwanzlutschen schweiger schwulette spast spasti strat stratocaster surinam tadschikistan
    thon tirana titte titten tittenfick tofte toro transsilvanien transsylvanien trentino tschechei
    tsuba unhcr unicef uralgebirge vario varusschlacht ventspils vicenza vogesen voigt votze werth
    wichsvorlage wiesn wilna zambesi zehntkampf zeller zoni zumindestens ägäis
""".split())

# Slurs and derogatory terms for groups of people.
OFFENSIVE = frozenset("""
    boche gypsy hottentotten itaker japs kanake kanaken krauts mulattin neger negerin negern negers
    nigger polacke schlitzauge schlitzaugen schwuchtel spast spasti squaw transe tschechei tunte tunten
    zigeuner zigeunerin zigeunerinnen zigeunern zigeuners zoni
""".split())

# Additional exclusions for Wordle solutions: vulgar, English or proper names, function words.
WORDLE_EXCLUDED = frozenset("""
    apollo arsch board break coach crack dingen drive einen ficken first honey huren kotze kotzen lesbe
    lover lunch muschi neger neptun nutte pisse sorry speed tussi türken vögeln
""".split())

# Additional exclusions for Spelling Bee answers: vulgar terms, imperative fragments and English words.
BEE_EXCLUDED = frozenset("""
    abgefuckt amber angelus arsch aufm auskotzen avec beat behalt beiß bitch blas boah board boarding
    bond bondage born break bridge bumsen bumst cake carmen champ clean cloud coeur daphne dash dates
    dope dothraki draft drag dragon draus drum duke easy elysium fick ficke ficken fickst fickt find
    fitz flame flick fließ force fotze fotzen freu game gant garnichts gate gates gebumst gefickt
    gewichst girl girls glock gmbh gran grande grid grip halo harm heros hunter hure huren hurenbock
    hüpf impact inter item jour juice kate kotze kris lake laßt lieg like love lover lunch läßt madison
    maid maquis master meld merci miez muschi mußt mußte möse müßt müßte nazi nazis nehm network page
    pair paßt pflanz pick picker pilar pitch point pscht punjabi quick rapunzel rick riech ritz rudolph
    rush sake sarge scheiß scheißt schenk schieb schlampe schlampen schließ schloß schulze schwör schäm
    security showtime signor signore singer stick style sure take tony touch trace train tuck unters
    vors vögeln vögelst vögelt walker walking want werf wichse wichsen wichser wißt wolfe wußte yeah
    zach
""".split())

# Corrections in the editorial category lists. Additions replace misspelled
# entries such as "morgendstern" and "zehntkampf".
THEME_REMOVALS = {
    "Obst und Gemüse": "bergpfirsich",
    "Verkehrsmittel": "dachseilbahn hangseilbahn",
    "Küche und Tisch": "kuchen salz wasser",
    "Gewürze und Küchenkräuter": "zuckerzimt",
    "Getränke": "chaisirup heißgetränk",
    "Gesteine und Mineralien": "gelbgold",
    "Weltraum und Astronomie": "morgendstern quecksilber",
    "Insekten": "färbermotte haferlaus",
    "Sport und Bewegung": "gerättauchen zehntkampf",
    "Am Körper": "fersen nieren",
}
THEME_ADDITIONS = {
    "Weltraum und Astronomie": "abendstern morgenstern",
    "Sport und Bewegung": "gerätetauchen zehnkampf",
    "Am Körper": "ferse niere",
}

EXCLUDED = OLD_SPELLINGS | FOREIGN_WORDS | NON_WORDS | OFFENSIVE


def refine(raw):
    """Turn the source build into the game lists and record what was retired."""
    themes = {}
    for theme, words in raw["themes"].items():
        kept = set(words) - set(THEME_REMOVALS.get(theme, "").split())
        themes[theme] = sorted(kept | set(THEME_ADDITIONS.get(theme, "").split()))
    theme_words = {word for words in themes.values() for word in words}
    words = (set(raw["words"]) - EXCLUDED) | theme_words
    wordle = set(raw["wordle"]) - EXCLUDED - WORDLE_EXCLUDED
    bee = set(raw["bee_words_v3"]) - EXCLUDED - BEE_EXCLUDED
    bee_common = set(raw["bee_common_v3"]) & bee
    return {
        "words": sorted(words), "wordle": sorted(wordle),
        # Spelling Bee version 2 lists stay unchanged for saved games.
        "bee_words": raw["bee_words"], "bee_common": raw["bee_common"],
        "themes": themes, "bee_words_v4": sorted(bee), "bee_common_v4": sorted(bee_common),
        "retired": {
            "words": sorted(set(raw["words"]) - words), "words_added": sorted(words - set(raw["words"])),
            "wordle": sorted(set(raw["wordle"]) - wordle),
            "bee_words_v3": sorted(set(raw["bee_words_v3"]) - bee),
            "bee_common_v3": sorted(set(raw["bee_common_v3"]) - bee_common),
            "themes": {theme: sorted(set(raw["themes"][theme]) - set(themes[theme])) for theme in themes
                       if set(raw["themes"][theme]) != set(themes[theme])},
            "themes_added": {theme: sorted(set(themes[theme]) - set(raw["themes"][theme])) for theme in themes
                             if set(themes[theme]) - set(raw["themes"][theme])},
        },
    }


def legacy(data):
    """Rebuild the unrefined lists that older generator versions draw from."""
    retired = data["retired"]
    themes = {theme: sorted((set(words) - set(retired["themes_added"].get(theme, ())))
                            | set(retired["themes"].get(theme, ())))
              for theme, words in data["themes"].items()}
    return {
        "words": sorted((set(data["words"]) - set(retired["words_added"])) | set(retired["words"])),
        "wordle": sorted(set(data["wordle"]) | set(retired["wordle"])),
        "bee_words": data["bee_words"], "bee_common": data["bee_common"], "themes": themes,
        "bee_words_v3": sorted(set(data["bee_words_v4"]) | set(retired["bee_words_v3"])),
        "bee_common_v3": sorted(set(data["bee_common_v4"]) | set(retired["bee_common_v3"])),
    }


def write(data):
    DATA.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    current = json.loads(DATA.read_text(encoding="utf-8"))
    raw = legacy(current) if "retired" in current else current
    refined = refine(raw)
    if legacy(refined) != {key: raw[key] for key in legacy(refined)}:
        raise SystemExit("Die zurückgezogenen Wörter rekonstruieren die Ausgangslisten nicht.")
    write(refined)
