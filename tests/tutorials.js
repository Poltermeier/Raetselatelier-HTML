// Run inside the catalog page. Follow each authored solution via the actual
// tutorial controls and verify that the final explanation is reachable.
async () => {
    const { stepsFor } = await import("./browser/tutorial-steps.js");
    const find = selector => document.querySelector(selector);
    const art = find("#tutorial-art");
    const next = find("#tutorial-next");
    const clickButtons = (...indices) => {
        for (const index of indices) art.querySelectorAll("button")[index].click();
    };
    const custom = {
        labyrinth: () => clickButtons(1, 3),
        teilbarkeit: () => clickButtons(4, 5),
        schlaengelwort: () => clickButtons(0, 3, 1, 2),
        "woerter-im-wort": () => {
            art.querySelector("input").value = "GARTEN";
            clickButtons(0);
        },
        regelmutation: () => clickButtons(0, 1),
        "unzuverlaessiger-solver": () => clickButtons(1, 2),
        stromnetz: () => {
            art.querySelectorAll("select").forEach((select, i) => {
                select.value = [4, 1, 2, 2, 1][i];
                select.dispatchEvent(new Event("change"));
            });
            clickButtons(0);
        },
        ermittlungsakte: () => clickButtons(0, 3, 4),
        quoridor: () => clickButtons(17, 7, 2),
        "rotate-rings": () => clickButtons(3, 3, 1, 1),
        schaltmatrix: () => clickButtons(0, 4, 8),
        "pontifex-hashikake": () => clickButtons(0, 0)
    };
    const cards = [...document.querySelectorAll(".puzzle-card")];
    if (!cards.length) throw Error("No catalog entries");
    for (const card of cards) {
        const id = card.dataset.puzzle;
        const exercise = stepsFor(id);
        const check = (condition, message) => {
            if (!condition) throw Error(id + ": " + message);
        };
        card.click();
        find("#setup-tutorial").click();
        next.click();
        check(next.disabled, "exercise skipped");
        if (!exercise) {
            check(custom[id], "missing interactive exercise");
            custom[id]();
        } else {
            check(exercise.steps.length >= 2, "short exercise");
            for (const step of exercise.steps) {
                check(step.prompt.every(Boolean) && step.prompt.includes(find("#tutorial-instruction").textContent), "missing prompt");
                check(art.scrollWidth <= art.clientWidth + 1, "clipped board");
                const target = exercise.keys ?
                    [...art.querySelectorAll(".lesson-keys button")].find(button => button.dataset.key === step.answer) :
                    art.querySelector(".lesson-grid").children[step.answer];
                check(target?.matches("button:enabled") && target.offsetWidth > 0, "unreachable move");
                target.click();
            }
        }
        check(!next.disabled, "cannot finish");
        next.click();
        check(find("#tutorial-instruction").textContent.length > 10, "missing explanation");
        next.click();
        check(!find("#tutorial-dialog").open, "tutorial left open");
        find('[data-close="puzzle-setup"]').click();
    }
    return cards.length;
}
