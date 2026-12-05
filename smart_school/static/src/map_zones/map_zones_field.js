import { Component, onPatched, proxy, signal, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { imageUrl } from "@web/core/utils/urls";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

/** Return the position of a pointer event in percent of ``element``, kept on it. */
export function pointerPercent(ev, element) {
    const box = element.getBoundingClientRect();
    const clamp = (value) => Math.round(Math.min(100, Math.max(0, value)) * 100) / 100;
    return {
        x: clamp(((ev.clientX - box.left) / box.width) * 100),
        y: clamp(((ev.clientY - box.top) / box.height) * 100),
    };
}

export class MapZonesField extends Component {
    static template = "smart_school.MapZonesField";

    props = useProps(standardFieldProps);
    mapRef = signal.ref();
    rootRef = signal.ref();

    setup() {
        // the spot being dragged: its id and position until it is dropped
        this.state = proxy({ drag: null, focusId: null });
        onPatched(() => {
            if (this.state.focusId) {
                this.rootRef()
                    ?.querySelector(`[data-zone-id="${this.state.focusId}"] input`)
                    ?.focus();
                this.state.focusId = null;
            }
        });
    }

    list() {
        return this.props.record.data[this.props.name];
    }

    imageSrc() {
        const record = this.props.record;
        const data = record.data.image;
        if (!data) {
            return "";
        }
        if (data.content) {
            return `data:image/png;base64,${data.content}`;
        }
        return imageUrl(record.resModel, record.resId, "image", { unique: data.checksum });
    }

    position(zone) {
        const drag = this.state.drag;
        if (drag && drag.id === zone.id) {
            return drag;
        }
        return { x: zone.data.pos_x, y: zone.data.pos_y };
    }

    spotStyle(zone) {
        const { x, y } = this.position(zone);
        return `left: ${x}%; top: ${y}%;`;
    }

    onMapPointerDown(ev) {
        this.pressedAt = { x: ev.clientX, y: ev.clientY };
    }

    async onMapClick(ev) {
        const pressedAt = this.pressedAt;
        this.pressedAt = null;
        // a drag over the map is not a click to add a spot
        const dragged =
            !pressedAt || Math.hypot(ev.clientX - pressedAt.x, ev.clientY - pressedAt.y) > 6;
        if (this.props.readonly || dragged || ev.target.closest(".o_school_map_zones_spot")) {
            return;
        }
        const { x, y } = pointerPercent(ev, this.mapRef());
        const list = this.list();
        const sequence = Math.max(0, ...list.records.map((zone) => zone.data.sequence)) + 1;
        const zone = await list.addNewRecord({ position: "bottom" });
        await zone.update({ pos_x: x, pos_y: y, sequence });
        this.state.focusId = zone.id;
    }

    onSpotPointerDown(ev, zone) {
        ev.stopPropagation();
        if (this.props.readonly) {
            return;
        }
        ev.currentTarget.setPointerCapture(ev.pointerId);
        this.state.drag = { id: zone.id, ...this.position(zone) };
    }

    onSpotPointerMove(ev, zone) {
        if (this.state.drag?.id === zone.id) {
            Object.assign(this.state.drag, pointerPercent(ev, this.mapRef()));
        }
    }

    async onSpotPointerUp(ev, zone) {
        const drag = this.state.drag;
        if (drag?.id !== zone.id) {
            return;
        }
        this.state.drag = null;
        await zone.update({ pos_x: drag.x, pos_y: drag.y });
    }

    onLabelChange(ev, zone) {
        return zone.update({ label: ev.target.value });
    }

    deleteZone(zone) {
        return this.list().delete(zone);
    }

    deleteLabel(number) {
        return _t("Delete spot %s", number);
    }
}

registry.category("fields").add("school_map_zones", {
    component: MapZonesField,
    displayName: _t("Map spots"),
    supportedTypes: ["one2many"],
    useSubView: true,
});
