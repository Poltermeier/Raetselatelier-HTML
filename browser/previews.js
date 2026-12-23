export function preview(puzzle, language) {
    const suffix = language === "en" && puzzle.enPreview ? ".en" : "";
    const image = document.createElement("img");
    image.src = new URL(`./preview-assets/${puzzle.id}${suffix}.webp?v=${["binaersystem", "suchsel", "wortspur", "lichtstrahl"].includes(puzzle.id) ? 21 : 20}`, import.meta.url).href;
    image.alt = "";
    image.decoding = "async";
    image.draggable = false;
    return image;
}
