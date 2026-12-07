import { Component, onWillDestroy, onWillStart, proxy, useProps } from "@odoo/owl";
import { deserializeDate, formatDate } from "@web/core/l10n/dates";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { Mutex } from "@web/core/utils/concurrency";
import { useService } from "@web/core/utils/hooks";
import { Layout } from "@web/search/layout";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";
import { SchoolLab } from "./lab/lab";
import { SchoolLongDivision } from "./long_division";
import { SchoolMapLabel } from "./map_label";
import { SchoolMapPuzzle } from "./map_puzzle";
import { canSpeak, loadVoices, playEffect, speak, stopSpeaking } from "./school_speech";

const SETTINGS_KEY = "smart_school.sound";
const SUBJECT_COLORS = ["#2e7d32", "#c62828", "#ef6c00", "#f9a825", "#1565c0", "#6a1b9a"];

export class SchoolPractice extends Component {
    static template = "smart_school.Practice";
    static components = { Layout, SchoolLab, SchoolLongDivision, SchoolMapLabel, SchoolMapPuzzle };

    props = useProps(standardActionServiceProps);

    setup() {
        this.orm = useService("orm");
        this.mutex = new Mutex();
        this.state = proxy({
            home: null,
            subjectId: 0,
            practice: null,
            profile: null,
            result: null,
            answerText: "",
            error: "",
            // this visit of the skill: answers given, seconds spent, last SmartScore change
            session: { answered: 0, elapsed: 0, delta: 0 },
            ...this.loadSettings(),
        });
        // seconds spent on the question shown, sent with the answer
        this.questionSeconds = 0;
        // time spent on another tab or window does not count
        const timer = setInterval(() => {
            if (!this.state.practice || document.hidden) {
                return;
            }
            this.state.session.elapsed++;
            if (!this.state.result) {
                this.questionSeconds++;
            }
        }, 1000);
        onWillStart(() => Promise.all([this.loadHome(), loadVoices()]));
        onWillDestroy(() => {
            clearInterval(timer);
            stopSpeaking();
        });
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

    enterSkill(skill) {
        this.state.session = { answered: 0, elapsed: 0, delta: 0 };
        return this.startSkill(skill);
    }

    async startSkill(skill) {
        this.state.result = null;
        this.state.practice = await this.orm.call("school.student", "get_practice_question", [
            skill.id,
        ]);
        this.state.answerText = "";
        this.questionSeconds = 0;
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
                this.questionSeconds,
            ]);
            const session = this.state.session;
            session.answered++;
            session.delta = result.smart_score - this.state.practice.smart_score;
            this.state.result = { ...result, given: value };
            if (this.state.sound) {
                stopSpeaking();
                playEffect(
                    result.just_mastered ? "mastered" : result.is_correct ? "correct" : "wrong"
                );
            }
            this.state.practice.smart_score = result.smart_score;
            this.state.practice.progress = result.progress;
            this.state.home.student = result.student;
        });
    }

    checkDivisionStep(index, values) {
        return this.orm.call("school.student", "check_division_step", [
            this.state.practice.question.id,
            index,
            values,
        ]);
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

    async openProfile() {
        stopSpeaking();
        this.state.profile = await this.orm.call("school.student", "get_practice_profile", []);
    }

    async closeProfile() {
        this.state.profile = null;
        await this.loadHome();
    }

    dateLabel(date) {
        return date ? formatDate(deserializeDate(date)) : "";
    }

    percent(part, total) {
        return total ? Math.round((100 * part) / total) : 0;
    }

    profileSummary() {
        const { mastered, total, left } = this.state.profile;
        return _t("You mastered %(mastered)s of the %(total)s skills of your grade: %(left)s left.", {
            mastered,
            total,
            left,
        });
    }

    toMasteryLabel(left) {
        return _t("%s right answers at least to master it", left);
    }

    acceptedNewsLabel() {
        const news = this.state.home.review_news;
        return _t("Your teacher accepted %(count)s of your answers: +%(points)s points!", {
            count: news.accepted,
            points: news.xp,
        });
    }

    rejectedNewsLabel() {
        return _t(
            "Your teacher did not accept %(count)s of your answers: read the model answers again.",
            { count: this.state.home.review_news.rejected }
        );
    }

    elapsedLabel() {
        const seconds = this.state.session.elapsed;
        const pad = (value) => String(value).padStart(2, "0");
        const hours = Math.floor(seconds / 3600);
        const clock = `${pad(Math.floor((seconds % 3600) / 60))}:${pad(seconds % 60)}`;
        return hours ? `${hours}:${clock}` : clock;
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
