import { Component, proxy, signal, t, useProps } from "@odoo/owl";
import { pointerPercent } from "../map_zones/map_zones_field";

// a piece dropped farther than this from every slot, in percent of the map width, goes back
const DROP_DISTANCE = 15;
// a pointer that moved less than this, in pixels, tapped the piece instead of dragging it
const TAP_DISTANCE = 6;
// the pieces wait smaller in the tray, so that the map and the tray fit on one screen
const TRAY_SCALE = 0.4;

export class SchoolMapPuzzle extends Component {
    static template = "smart_school.MapPuzzle";

    props = useProps({
        question: t.object(),
        result: t.object().optional(),
        onSubmit: t.function(),
        onRead: t.function(),
    });
    mapRef = signal.ref();

    setup() {
        this.state = proxy({
            // zone id -> index of the piece put on it
            placed: {},
            selected: null,
            // the piece being dragged, with the pointer position on the screen
            drag: null,
        });
    }

    zones() {
        return this.props.question.zones;
    }

    pieceOf(zone) {
        const index = this.state.placed[zone.id];
        return index === undefined ? null : { index, ...this.props.question.pieces[index] };
    }

    freePieces() {
        const used = new Set(Object.values(this.state.placed));
        return this.props.question.pieces
            .map((piece, index) => ({ ...piece, index }))
            .filter((piece) => !used.has(piece.index));
    }

    isComplete() {
        return this.zones().every((zone) => zone.id in this.state.placed);
    }

    zoneResult(zone) {
        return this.props.result?.zone_results.find((result) => result.id === zone.id);
    }

    placedClass(zone) {
        const result = this.zoneResult(zone);
        if (result) {
            return result.is_correct ? "o_school_puzzle_right" : "o_school_puzzle_wrong";
        }
        return "";
    }

    placedStyle(zone, piece) {
        return `left: ${zone.x}%; top: ${zone.y}%; width: ${piece.width}%;`;
    }

    labelStyle(zone) {
        return `left: ${zone.x}%; top: ${zone.y}%;`;
    }

    trayStyle(piece) {
        return `width: ${piece.width * TRAY_SCALE}cqw;`;
    }

    dragStyle() {
        const { x, y, width } = this.state.drag;
        return `left: ${x}px; top: ${y}px; width: ${width}cqw;`;
    }

    place(index, zone) {
        const placed = this.state.placed;
        for (const [zoneId, pieceIndex] of Object.entries(placed)) {
            if (pieceIndex === index) {
                delete placed[zoneId];
            }
        }
        // a piece already on the slot goes back to the tray
        placed[zone.id] = index;
        this.state.selected = null;
    }

    onPiecePointerDown(ev, piece) {
        if (this.props.result) {
            return;
        }
        ev.currentTarget.setPointerCapture(ev.pointerId);
        this.state.drag = {
            index: piece.index,
            image: piece.image,
            width: piece.width,
            startX: ev.clientX,
            startY: ev.clientY,
            x: ev.clientX,
            y: ev.clientY,
            moved: false,
        };
    }

    onPiecePointerMove(ev) {
        const drag = this.state.drag;
        if (!drag) {
            return;
        }
        drag.x = ev.clientX;
        drag.y = ev.clientY;
        drag.moved ||= Math.hypot(ev.clientX - drag.startX, ev.clientY - drag.startY) > TAP_DISTANCE;
    }

    onPiecePointerUp(ev, piece) {
        const drag = this.state.drag;
        this.state.drag = null;
        if (!drag) {
            return;
        }
        if (!drag.moved) {
            this.selectPiece(piece);
            return;
        }
        const zone = this.nearestZone(ev);
        if (zone) {
            this.place(piece.index, zone);
        }
    }

    onPiecePointerCancel() {
        this.state.drag = null;
    }

    nearestZone(ev, zones = this.zones()) {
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
        for (const zone of zones) {
            // distances in percent of the width on both axes
            const distance = Math.hypot(point.x - zone.x, (point.y - zone.y) * ratio);
            if (distance <= nearestDistance) {
                nearest = zone;
                nearestDistance = distance;
            }
        }
        return nearest;
    }

    selectPiece(piece) {
        if (this.props.result) {
            return;
        }
        this.state.selected = this.state.selected === piece.index ? null : piece.index;
        this.props.onRead(piece.label);
    }

    onMapClick(ev) {
        if (this.props.result) {
            return;
        }
        if (this.state.selected !== null) {
            const zone = this.nearestZone(ev);
            if (zone) {
                this.place(this.state.selected, zone);
            }
            return;
        }
        // the box of a placed piece covers its neighbours: take back the nearest one
        const placed = this.zones().filter((zone) => zone.id in this.state.placed);
        const zone = this.nearestZone(ev, placed);
        if (zone) {
            delete this.state.placed[zone.id];
        }
    }

    submit() {
        if (!this.isComplete() || this.props.result) {
            return;
        }
        const pieces = this.props.question.pieces;
        const answer = {};
        for (const [zoneId, index] of Object.entries(this.state.placed)) {
            answer[zoneId] = pieces[index].label;
        }
        this.props.onSubmit(answer);
    }
}
