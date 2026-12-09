export function preview(puzzle, language) {
    const suffix = language === "en" && puzzle.enPreview ? ".en" : "";
    const image = document.createElement("img");
    image.src = new URL(`./preview-assets/${puzzle.id}${suffix}.webp?v=17`, import.meta.url).href;
    image.alt = "";
    image.decoding = "async";
    image.draggable = false;
    return image;
}
