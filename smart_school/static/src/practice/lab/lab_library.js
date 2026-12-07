import { _t } from "@web/core/l10n/translation";

// The keys are those of models/school_question_lab.py: add a key on both sides.

export const ACTION_KINDS = {
    collect_gas: ["jar"],
    candle: ["jar"],
    blow: ["bag"],
    limewater: ["jar", "bag", "test_tube"],
};

const GASES_WITH_CO2 = ["carbon_dioxide", "after_burning", "exhaled_air"];

export function contentLabel(content) {
    return {
        oxygen: _t("Oxygen"),
        nitrogen: _t("Nitrogen"),
        carbon_dioxide: _t("Carbon dioxide"),
        room_air: _t("Room air"),
        empty: _t("Empty bag"),
    }[content] || "";
}

/** Return the formula to write in a vessel holding ``gas``: the gas itself, or the carbon
 * dioxide breathed out; "" for room air. */
export function gasFormula(gas) {
    return { oxygen: "O₂", nitrogen: "N₂", carbon_dioxide: "CO₂", exhaled_air: "CO₂" }[gas] || "";
}

export function actionLabel(action) {
    return {
        collect_gas: _t("Collect the gas"),
        candle: _t("Lower a burning candle"),
        blow: _t("Blow into the bag"),
        limewater: _t("Add limewater and shake"),
    }[action] || "";
}

/** Return the state of a vessel before the experiment. */
export function initialState(vessel) {
    return {
        gas: vessel.content,
        water: vessel.kind === "jar" && ["oxygen", "nitrogen", "carbon_dioxide"].includes(vessel.content) ? 1 : 0,
        candle: null,
        turbidity: null,
        inflated: vessel.content !== "empty",
        bubbling: false,
    };
}

/**
 * Return the state of a vessel after ``action``, and the sentence telling what happened.
 * The rules follow the textbook experiments of the air and burning lesson.
 */
export function applyAction(state, action) {
    const next = { ...state, bubbling: false };
    switch (action) {
        case "collect_gas":
            if (state.water) {
                return { state: { ...next, water: 0, bubbling: true }, caption: _t("The gas filled the jar") };
            }
            break;
        case "candle":
            if (state.gas === "oxygen") {
                return {
                    state: { ...next, candle: "bright_out" },
                    caption: _t("The candle burnt brighter, then went out when the oxygen ran out"),
                };
            }
            if (["nitrogen", "carbon_dioxide"].includes(state.gas)) {
                return { state: { ...next, candle: "out" }, caption: _t("The candle went out at once") };
            }
            if (state.gas === "room_air") {
                return {
                    state: { ...next, candle: "burnt_out", gas: "after_burning" },
                    caption: _t("The candle burnt for a while, then went out"),
                };
            }
            break;
        case "blow":
            if (state.gas === "empty") {
                return {
                    state: { ...next, inflated: true, gas: "exhaled_air" },
                    caption: _t("The bag filled with the air we breathe out"),
                };
            }
            break;
        case "limewater":
            if (GASES_WITH_CO2.includes(state.gas)) {
                return { state: { ...next, turbidity: "milky" }, caption: _t("The limewater turned milky") };
            }
            if (state.gas === "room_air") {
                return { state: { ...next, turbidity: "faint" }, caption: _t("The limewater stayed almost clear") };
            }
            return { state: { ...next, turbidity: "clear" }, caption: _t("The limewater stayed clear") };
    }
    return { state: next, caption: _t("No change") };
}
