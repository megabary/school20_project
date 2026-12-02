import { Component, onWillStart, proxy, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { Mutex } from "@web/core/utils/concurrency";
import { useService } from "@web/core/utils/hooks";
import { Layout } from "@web/search/layout";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

const SUBJECT_COLORS = ["#2e7d32", "#c62828", "#ef6c00", "#f9a825", "#1565c0", "#6a1b9a"];

export class SchoolPractice extends Component {
    static template = "smart_school.Practice";
    static components = { Layout };

    props = useProps(standardActionServiceProps);

    setup() {
        this.orm = useService("orm");
        this.mutex = new Mutex();
        this.state = proxy({
            home: null,
            subjectId: 0,
            practice: null,
            result: null,
            answerText: "",
            error: "",
        });
        onWillStart(() => this.loadHome());
    }

    async loadHome() {
        try {
            this.state.home = await this.orm.call("school.student", "get_practice_home", []);
        } catch (error) {
            this.state.error = error.data?.message || _t("The practice could not be loaded.");
            return;
        }
        const subjects = this.state.home.subjects;
        if (!subjects.some((subject) => subject.id === this.state.subjectId)) {
            this.state.subjectId = subjects.length ? subjects[0].id : 0;
        }
    }

    subjectColor(subject) {
        return SUBJECT_COLORS[subject.color % SUBJECT_COLORS.length];
    }

    currentSubject() {
        return this.state.home.subjects.find((subject) => subject.id === this.state.subjectId);
    }

    selectSubject(subject) {
        this.state.subjectId = subject.id;
    }

    scoreLabel(skill) {
        if (skill.is_mastered) {
            return _t("Mastered");
        }
        return skill.answer_count ? _t("SmartScore %s", skill.smart_score) : _t("Not started");
    }

    async startSkill(skill) {
        this.state.result = null;
        this.state.practice = await this.orm.call("school.student", "get_practice_question", [
            skill.id,
        ]);
        this.state.answerText = "";
    }

    answer(value) {
        if (this.state.result) {
            return;
        }
        return this.mutex.exec(async () => {
            if (this.state.result) {
                return;
            }
            const result = await this.orm.call("school.student", "submit_practice_answer", [
                this.state.practice.question.id,
                value,
            ]);
            this.state.result = { ...result, given: value };
            this.state.practice.smart_score = result.smart_score;
            this.state.home.student = result.student;
        });
    }

    submitText() {
        const text = this.state.answerText.trim();
        if (text) {
            return this.answer(text);
        }
    }

    next() {
        return this.startSkill(this.state.practice.skill);
    }

    async backHome() {
        this.state.practice = null;
        this.state.result = null;
        await this.loadHome();
    }

    choiceClass(choice) {
        const result = this.state.result;
        if (!result) {
            return "btn-outline-primary";
        }
        if (choice.text === result.correct_answer) {
            return "btn-success";
        }
        return choice.id === result.given ? "btn-danger" : "btn-outline-secondary";
    }

    booleanClass(value) {
        const result = this.state.result;
        if (!result) {
            return "btn-outline-primary";
        }
        const correct = result.is_correct ? result.given : !result.given;
        if (value === correct) {
            return "btn-success";
        }
        return value === result.given ? "btn-danger" : "btn-outline-secondary";
    }
}

registry.category("actions").add("smart_school.practice", SchoolPractice);
