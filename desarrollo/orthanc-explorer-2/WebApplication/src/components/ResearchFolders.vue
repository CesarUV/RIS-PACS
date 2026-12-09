<script>
export default {
    props: {
        labels: {
            type: Array,
            default: () => []
        },
        counts: {
            type: Object,
            default: () => ({})
        },
        selected: {
            type: Array,
            default: () => []
        }
    },

    emits: ["select"],

    computed: {
        projects() {
            const projects = {};

            for (const label of [...this.labels].sort()) {
                const parts = label.split("-");

                const root = parts[0] === "Proyecto"
                    && parts.length >= 2
                    ? parts.slice(0, 2).join("-")
                    : label;

                if (!projects[root]) {
                    projects[root] = {
                        name: root.replace(/^Proyecto-/, ""),
                        label: root,
                        exists: this.labels.includes(root),
                        children: []
                    };
                }

                if (label !== root) {
                    projects[root].children.push({
                        name: label.slice(root.length + 1),
                        label: label
                    });
                }
            }

            return Object.values(projects);
        }
    }
};
</script>

<template>
    <div class="research-tree">
        <details open>
            <summary class="tree-title">
                <i class="fa fa-tags"></i>
                Etiquetas
            </summary>

            <details v-for="project in projects"
                     :key="project.label"
                     class="project">

                <summary>
                    <i class="fa fa-tag tag-icon"></i>
                    {{ project.name }}
                    <span class="count">
                        {{ counts[project.label] }}
                    </span>
                </summary>

                <button v-if="project.exists"
                        class="folder-row"
                        :class="{active: selected.includes(project.label)}"
                        @click="$emit('select', project.label)">
                    <i class="fa fa-folder-open"></i>
                    Todos los estudios
                </button>

                <button v-for="child in project.children"
                        :key="child.label"
                        class="folder-row"
                        :class="{active: selected.includes(child.label)}"
                        @click="$emit('select', child.label)">
                    <i class="fa fa-folder"></i>
                    {{ child.name }}
                    <span class="count">
                        {{ counts[child.label] }}
                    </span>
                </button>

            </details>
        </details>
    </div>
</template>

<style scoped>
.research-tree {
    padding: 8px 4px;
    font-family: inherit;
    font-size: 13px;
    text-align: left;
    line-height: 1.5;
}

.tree-title {
    font-weight: 600;
    padding: 8px 4px;
}

.project {
    margin-left: 12px;
}

summary {
    cursor: pointer;
    padding: 7px 2px;
}

.tag-icon {
    color: #65cce5;
}

.folder-row {
    display: flex;
    align-items: center;
    gap: 7px;
    width: calc(100% - 12px);
    margin-left: 12px;
    padding: 7px 5px;
    border: none;
    background: transparent;
    color: inherit;
    font-size: 12px;
    text-align: left;
    cursor: pointer;
    overflow-wrap: anywhere;
}

.folder-row:hover,
.folder-row.active {
    background: var(--nav-side-selected-bg-color);
}

.fa-folder,
.fa-folder-open {
    color: #d6ad45;
}

.count {
    margin-left: auto;
    opacity: 0.8;
}
</style>
