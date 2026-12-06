import { Component, proxy, signal, t, useEffect, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";

const ARABIC_DIGITS = /[٠-٩۰-۹]/g;

/** Return the number typed in ``text``, Arabic digits included, or null. */
function toNumber(text) {
    const ascii = String(text ?? "")
        .trim()
        .replace(ARABIC_DIGITS, (digit) => String(digit.charCodeAt(0) & 0xf));
    return /^\d+$/.test(ascii) ? Number(ascii) : null;
}

/**
 * Return the rows written under the dividend, as on paper: for each step whose quotient
 * digit is not zero, its product and the difference, then the digits brought down next
 * to the last difference. A cell is { col, text, drop }, col counting the dividend's digits.
 */
function paperRows(dividend, steps, ends, upTo) {
    const rows = [];
    const cellsOf = (number, end) =>
        [...String(number)].map((text, index, all) => ({
            col: end - all.length + 1 + index,
            text,
        }));
    for (let index = 0; index < steps.length; index++) {
        const step = steps[index];
        if (index > 0 && rows.length) {
            rows.at(-1).cells.push({ col: ends[index], text: dividend[ends[index]], drop: true });
        }
        if (step.digit) {
            rows.push({ kind: "product", cells: cellsOf(step.product, ends[index]) });
            rows.push({ kind: "difference", cells: cellsOf(step.difference, ends[index]) });
        }
    }
    // the digit brought down for the step being worked on
    if (upTo > 0 && upTo < ends.length && rows.length) {
        rows.at(-1).cells.push({ col: ends[upTo], text: dividend[ends[upTo]], drop: true });
    }
    // a difference of 0 followed by the digits brought down is not part of the number read
    for (const row of rows) {
        if (row.kind === "difference" && row.cells.length > 1 && row.cells[0].text === "0") {
            row.cells[0].faded = true;
        }
    }
    return rows;
}

export class SchoolLongDivision extends Component {
    static template = "smart_school.LongDivision";

    props = useProps({
        question: t.object(),
        result: t.object().optional(),
        onSubmit: t.function(),
        checkStep: t.function(),
    });
    inputRef = signal.ref();

    setup() {
        this.state = proxy({
            // the steps found right: { digit, product, difference } numbers
            steps: [],
            // the values of the step being worked on, found right so far
            current: null,
            phase: "digit",
            value: "",
            wrong: false,
            hint: "",
            mistakes: 0,
            busy: false,
        });
        useEffect(() => {
            this.state.phase;
            this.state.steps.length;
            this.inputRef()?.focus();
        });
    }

    division() {
        return this.props.question.division;
    }

    ends() {
        return this.division().steps.map((step) => step.end_col);
    }

    index() {
        return this.state.steps.length;
    }

    isWorking() {
        return !this.props.result && this.state.phase !== "done";
    }

    partial() {
        const { dividend } = this.division();
        const index = this.index();
        const end = this.ends()[index];
        if (index === 0) {
            return Number(dividend.slice(0, end + 1));
        }
        return this.state.steps[index - 1].difference * 10 + Number(dividend[end]);
    }

    gridStyle() {
        return `grid-template-columns: auto repeat(${this.division().dividend.length}, 1.5em);`;
    }

    cellStyle(row, col, span = 1) {
        // the first grid column holds the divisor
        return `grid-row: ${row}; grid-column: ${col + 2} / span ${span};`;
    }

    /** Return the layout drawn: from the server's solution once answered. */
    layout() {
        const ends = this.ends();
        const { dividend } = this.division();
        if (this.props.result?.division_solution?.length) {
            const solution = this.props.result.division_solution;
            return {
                quotient: solution.map((step, index) => ({ col: ends[index], text: String(step.digit) })),
                rows: paperRows(dividend, solution, ends, solution.length),
            };
        }
        const steps = this.state.steps;
        return {
            quotient: steps.map((step, index) => ({ col: ends[index], text: String(step.digit) })),
            rows: paperRows(dividend, steps, ends, steps.length),
        };
    }

    /** Return where the input of the current phase goes. */
    inputPlace() {
        const layout = this.layout();
        const end = this.ends()[this.index()];
        const span = Math.min(end + 1, this.division().divisor.length + 1);
        const row = 3 + layout.rows.length;
        if (this.state.phase === "digit") {
            return { row: 1, col: end, span: 1 };
        }
        if (this.state.phase === "product") {
            return { row, col: end - span + 1, span };
        }
        if (this.state.phase === "difference") {
            return { row: row + 1, col: end - span + 1, span };
        }
        return null;
    }

    /** Return the cells of the current step already found: its digit and its product. */
    pending() {
        const current = this.state.current;
        if (!current) {
            return null;
        }
        const end = this.ends()[this.index()];
        const row = 3 + this.layout().rows.length;
        const product = "product" in current
            ? [...String(current.product)].map((text, index, all) => ({
                  col: end - all.length + 1 + index,
                  text,
              }))
            : [];
        return { digit: { col: end, text: String(current.digit) }, product, row };
    }

    hint() {
        const divisor = this.division().divisor;
        const current = this.state.current || {};
        switch (this.state.phase) {
            case "digit":
                return _t("How many times does %(divisor)s go into %(partial)s?", {
                    divisor,
                    partial: this.partial(),
                });
            case "product":
                return _t("Multiply %(digit)s × %(divisor)s", { digit: current.digit, divisor });
            case "difference":
                return _t("Subtract %(product)s from %(partial)s", {
                    product: current.product,
                    partial: this.partial(),
                });
            default:
                return _t("The remainder is what is left after the last subtraction: it is smaller than %(divisor)s.", {
                    divisor,
                });
        }
    }

    question() {
        switch (this.state.phase) {
            case "digit":
                return _t("Write the next digit of the quotient");
            case "product":
                return _t("Write the product");
            case "difference":
                return _t("Write the difference");
            default:
                return _t("Write the remainder");
        }
    }

    /** Return why a division with the right quotient was not counted right, if so. */
    mistakesNote() {
        const result = this.props.result;
        const mistakes = result?.given?.mistakes;
        if (!result || result.is_correct || !mistakes) {
            return "";
        }
        return mistakes === 1
            ? _t("One step was wrong on the first try. To count, every step must be right the first time.")
            : _t("%(count)s steps were wrong on the first try. To count, every step must be right the first time.", {
                  count: mistakes,
              });
    }

    showHint() {
        this.state.hint = this.hint();
    }

    onInput(ev) {
        this.state.value = ev.target.value;
        this.state.wrong = false;
    }

    async check() {
        const value = toNumber(this.state.value);
        if (value === null || this.state.busy || !this.isWorking()) {
            return;
        }
        if (this.state.phase === "remainder") {
            this.state.phase = "done";
            return this.props.onSubmit({
                steps: this.state.steps.map((step) => ({
                    digit: String(step.digit),
                    product: String(step.product),
                    difference: String(step.difference),
                })),
                remainder: String(value),
                mistakes: this.state.mistakes,
            });
        }
        const phase = this.state.phase;
        const current = { ...(this.state.current || {}), [phase]: value };
        if (phase === "digit" && value === 0) {
            // nothing to multiply: the partial dividend is the difference
            current.product = 0;
            current.difference = this.partial();
        }
        this.state.busy = true;
        let results;
        try {
            results = await this.props.checkStep(this.index(), {
                digit: String(current.digit),
                product: String(current.product ?? ""),
                difference: String(current.difference ?? ""),
            });
        } finally {
            this.state.busy = false;
        }
        if (!results[phase]) {
            this.state.mistakes++;
            this.state.wrong = true;
            return;
        }
        this.state.value = "";
        this.state.wrong = false;
        this.state.hint = "";
        if (phase === "digit" && value !== 0) {
            this.state.current = current;
            this.state.phase = "product";
        } else if (phase === "product") {
            this.state.current = current;
            this.state.phase = "difference";
        } else {
            this.state.steps.push(current);
            this.state.current = null;
            this.state.phase = this.index() < this.ends().length ? "digit" : "remainder";
        }
    }
}
