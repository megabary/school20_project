import { Component, proxy, signal, t, useProps } from "@odoo/owl";
import { pointerPercent } from "../map_zones/map_zones_field";

// a card dropped farther than this from every spot, in percent of the map width, goes back
const DROP_DISTANCE = 8;
// a pointer that moved less than this, in pixels, tapped the card instead of dragging it
const TAP_DISTANCE = 6;

export class SchoolMapLabel extends Component {
    static template = "smart_school.MapLabel";

    props = useProps({
        question: t.object(),
        result: t.object().optional(),
        onSubmit: t.function(),
        onRead: t.function(),
    });
    mapRef = signal.ref();

    setup() {
        this.state = proxy({
            // zone id -> index of the card put on it
            placed: {},
            selected: null,
            // the card being dragged, with the pointer position on the screen
            drag: null,
        });
    }

    zones() {
        return this.props.question.zones;
    }

    cardOf(zone) {
        const index = this.state.placed[zone.id];
        return index === undefined ? null : { index, text: this.props.question.cards[index] };
    }

    freeCards() {
        const used = new Set(Object.values(this.state.placed));
        return this.props.question.cards
            .map((text, index) => ({ text, index }))
            .filter((card) => !used.has(card.index));
    }

    isComplete() {
        return this.zones().every((zone) => zone.id in this.state.placed);
    }

    zoneResult(zone) {
        return this.props.result?.zone_results.find((result) => result.id === zone.id);
    }

    spotClass(zone) {
        const result = this.zoneResult(zone);
        if (result) {
            return result.is_correct ? "o_school_map_spot_right" : "o_school_map_spot_wrong";
        }
        return this.state.selected !== null ? "o_school_map_spot_target" : "";
    }

    spotStyle(zone) {
        return `left: ${zone.x}%; top: ${zone.y}%;`;
    }

    dragStyle() {
        const { x, y } = this.state.drag;
        return `left: ${x}px; top: ${y}px;`;
    }

    place(index, zone) {
        const placed = this.state.placed;
        for (const [zoneId, cardIndex] of Object.entries(placed)) {
            if (cardIndex === index) {
                delete placed[zoneId];
            }
        }
        placed[zone.id] = index;
        this.state.selected = null;
    }

    onCardPointerDown(ev, card) {
        if (this.props.result) {
            return;
        }
        ev.currentTarget.setPointerCapture(ev.pointerId);
        this.state.drag = {
            index: card.index,
            text: card.text,
            startX: ev.clientX,
            startY: ev.clientY,
            x: ev.clientX,
            y: ev.clientY,
            moved: false,
        };
    }

    onCardPointerMove(ev) {
        const drag = this.state.drag;
        if (!drag) {
            return;
        }
        drag.x = ev.clientX;
        drag.y = ev.clientY;
        drag.moved ||= Math.hypot(ev.clientX - drag.startX, ev.clientY - drag.startY) > TAP_DISTANCE;
    }

    onCardPointerUp(ev, card) {
        const drag = this.state.drag;
        this.state.drag = null;
        if (!drag) {
            return;
        }
        if (!drag.moved) {
            this.selectCard(card);
            return;
        }
        const zone = this.nearestZone(ev);
        if (zone) {
            this.place(card.index, zone);
        }
    }

    onCardPointerCancel() {
        this.state.drag = null;
    }

    nearestZone(ev) {
        const map = this.mapRef();
        const box = map.getBoundingClientRect();
        if (
            ev.clientX < box.left ||
            ev.clientX > box.right ||
            ev.clientY < box.top ||
            ev.clientY > box.bottom
        ) {
            return null;
        }
        const point = pointerPercent(ev, map);
        const ratio = box.height / box.width;
        let nearest = null;
        let nearestDistance = DROP_DISTANCE;
        for (const zone of this.zones()) {
            // distances in percent of the width on both axes
            const distance = Math.hypot(point.x - zone.x, (point.y - zone.y) * ratio);
            if (distance <= nearestDistance) {
                nearest = zone;
                nearestDistance = distance;
            }
        }
        return nearest;
    }

    selectCard(card) {
        if (this.props.result) {
            return;
        }
        this.state.selected = this.state.selected === card.index ? null : card.index;
        this.props.onRead(card.text);
    }

    onSpotClick(zone) {
        if (this.props.result) {
            return;
        }
        if (this.state.selected !== null) {
            this.place(this.state.selected, zone);
        } else if (zone.id in this.state.placed) {
            delete this.state.placed[zone.id];
        }
    }

    submit() {
        if (!this.isComplete() || this.props.result) {
            return;
        }
        const cards = this.props.question.cards;
        const answer = {};
        for (const [zoneId, index] of Object.entries(this.state.placed)) {
            answer[zoneId] = cards[index];
        }
        this.props.onSubmit(answer);
    }
}
