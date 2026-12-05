import { Component, onWillDestroy, onWillStart, proxy, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { Mutex } from "@web/core/utils/concurrency";
import { useService } from "@web/core/utils/hooks";
import { Layout } from "@web/search/layout";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";
import { SchoolMapLabel } from "./map_label";
import { canSpeak, loadVoices, playEffect, speak, stopSpeaking } from "./school_speech";

const SETTINGS_KEY = "smart_school.sound";
const SUBJECT_COLORS = ["#2e7d32", "#c62828", "#ef6c00", "#f9a825", "#1565c0", "#6a1b9a"];

export class SchoolPractice extends Component {
    static template = "smart_school.Practice";
    static components = { Layout, SchoolMapLabel };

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
            ...this.loadSettings(),
        });
        onWillStart(() => Promise.all([this.loadHome(), loadVoices()]));
        onWillDestroy(() => stopSpeaking());
    }

    loadSettings() {
        const defaults = { sound: true, autoRead: true };
        try {
            return { ...defaults, ...JSON.parse(window.localStorage.getItem(SETTINGS_KEY)) };
        } catch {
            return defaults;
        }
    }

    saveSettings() {
        const { sound, autoRead } = this.state;
        window.localStorage.setItem(SETTINGS_KEY, JSON.stringify({ sound, autoRead }));
    }

    toggleSound() {
        this.state.sound = !this.state.sound;
        if (!this.state.sound) {
            stopSpeaking();
        }
        this.saveSettings();
    }

    toggleAutoRead() {
        this.state.autoRead = !this.state.autoRead;
        this.saveSettings();
    }

    soundLabel() {
        return this.state.sound ? _t("Sound on: click to mute") : _t("Sound off: click to unmute");
    }

    canSpeak(text) {
        return this.state.sound && canSpeak(text);
    }

    canReadQuestion() {
        const question = this.state.practice.question;
        return this.state.sound && (Boolean(question.audio) || canSpeak(question.prompt));
    }

    readQuestion() {
        const question = this.state.practice.question;
        speak(question.prompt, question.audio);
    }

    read(text) {
        speak(text);
    }

    readCard(text) {
        if (this.canSpeak(text)) {
            this.read(text);
        }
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
        if (this.state.autoRead && this.canReadQuestion()) {
            this.readQuestion();
        }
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
            if (this.state.sound) {
                stopSpeaking();
                playEffect(
                    result.just_mastered ? "mastered" : result.is_correct ? "correct" : "wrong"
                );
            }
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
        stopSpeaking();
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
