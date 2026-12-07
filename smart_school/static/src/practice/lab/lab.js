import { Component, proxy, t, useProps } from "@odoo/owl";
import { actionLabel, applyAction, contentLabel, gasFormula, initialState } from "./lab_library";

export class SchoolLab extends Component {
    static template = "smart_school.Lab";

    props = useProps({
        question: t.object(),
        result: t.object().optional(),
        onSubmit: t.function(),
    });

    setup() {
        this.state = proxy({
            phase: "predict",
            prediction: null,
            conclusion: null,
            ...this.freshBench(),
        });
    }

    lab() {
        return this.props.question.lab;
    }

    freshBench() {
        return {
            actionIndex: 0,
            done: [],
            vessels: Object.fromEntries(
                this.lab().vessels.map((vessel) => [vessel.id, { ...initialState(vessel), caption: "" }])
            ),
        };
    }

    phase() {
        return this.props.result ? "result" : this.state.phase;
    }

    vesselLabel(vessel) {
        return vessel.label || contentLabel(vessel.content);
    }

    currentAction() {
        return this.lab().actions[this.state.actionIndex] || null;
    }

    currentActionLabel() {
        const action = this.currentAction();
        return action ? actionLabel(action.action) : "";
    }

    allActionsDone() {
        return this.state.actionIndex >= this.lab().actions.length;
    }

    canAct(vessel) {
        const action = this.currentAction();
        return (
            this.phase() === "experiment" &&
            !!action &&
            action.vessel_ids.includes(vessel.id) &&
            !this.state.done.includes(vessel.id)
        );
    }

    act(vessel) {
        if (!this.canAct(vessel)) {
            return;
        }
        const action = this.currentAction();
        const { state, caption } = applyAction(this.state.vessels[vessel.id], action.action);
        this.state.vessels[vessel.id] = { ...state, caption };
        this.state.done.push(vessel.id);
        if (action.vessel_ids.every((id) => this.state.done.includes(id))) {
            this.state.actionIndex++;
            this.state.done = [];
        }
    }

    restart() {
        Object.assign(this.state, this.freshBench());
    }

    predict(choiceId) {
        if (this.phase() !== "predict") {
            return;
        }
        this.state.prediction = choiceId;
        this.state.phase = "experiment";
    }

    toConclusion() {
        if (this.allActionsDone()) {
            this.state.phase = "conclude";
        }
    }

    conclude(choiceId) {
        if (this.phase() !== "conclude") {
            return;
        }
        this.state.conclusion = choiceId;
        this.props.onSubmit({ prediction: this.state.prediction, conclusion: choiceId });
    }

    stepClass(step) {
        const order = ["predict", "experiment", "conclude", "result"];
        const current = order.indexOf(this.phase());
        const index = order.indexOf(step);
        return index < current ? "o_school_lab_step_done" : index === current ? "o_school_lab_step_current" : "";
    }

    choiceClass(choiceId, chosenId) {
        return choiceId === chosenId ? "btn-primary" : "btn-outline-primary";
    }

    conclusionClass(choiceId) {
        const result = this.props.result;
        if (!result) {
            return this.choiceClass(choiceId, this.state.conclusion);
        }
        if (choiceId !== this.state.conclusion) {
            return "btn-outline-secondary";
        }
        return result.is_correct ? "btn-success" : "btn-danger";
    }

    // where the gas formula is written, many times, in a jar: [x, y] in the jar drawing
    formulaSpots = [[36, 50], [80, 56], [60, 48], [36, 72], [84, 80], [32, 100], [86, 108], [36, 130], [84, 134]];
    bagFormulaSpots = [[40, 60], [80, 62], [32, 84], [60, 76], [88, 88], [44, 104], [76, 108]];

    /** Return the formula written in a vessel once its gas is in, i.e. no water is left. */
    formula(vessel) {
        const state = this.vesselState(vessel);
        return state.water ? "" : gasFormula(state.gas);
    }

    vesselState(vessel) {
        return this.state.vessels[vessel.id];
    }

    vesselClass(vessel) {
        const state = this.vesselState(vessel);
        return {
            o_school_lab_actionable: this.canAct(vessel),
            o_school_lab_bubbling: state.bubbling,
            o_school_lab_flat: !state.inflated,
            // the candle is taken out before the limewater goes in
            [`o_school_lab_candle_${state.candle}`]: !!state.candle && !state.turbidity,
            [`o_school_lab_turbidity_${state.turbidity}`]: !!state.turbidity,
            o_school_lab_water_down: !state.water,
        };
    }
}
