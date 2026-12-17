"use strict";

const repository =
    "https://github.com/BlueCoreTechVanDenBrande/BlueCore-Archon";

const raw =
    "https://raw.githubusercontent.com/BlueCoreTechVanDenBrande/BlueCore-Archon/main/";

const screenshots = [
    ["01-main-interface.png", "Main interface"],
    ["02-command-list.png", "Command list"],
    ["03-button-view.png", "Command button view"],
    ["04-custom-colors-icons.png", "Custom colors and icons"],
    ["05-command-variables.png", "Dynamic command variables"],
    ["06-maintenance-workflows.png", "Maintenance workflows"],
    ["07-library-import.png", "Command library import"],
    ["08-execution-history.png", "Execution history"],
    ["09-keyboard-shortcuts.png", "Keyboard shortcuts"],
    ["10-about-archon.png", "About BlueCore Archon"]
];

const gallery = document.getElementById("gallery");
const lightbox = document.getElementById("lightbox");
const lightboxImage = document.getElementById("lightbox-image");
const lightboxCaption = document.getElementById("lightbox-caption");

screenshots.forEach(([filename, title], index) => {
    const button = document.createElement("button");
    button.className = "gallery-item";

    const image = document.createElement("img");
    image.src = raw + "screenshots/" + filename;
    image.alt = title;
    image.loading = index === 0 ? "eager" : "lazy";
    image.width = 1600;
    image.height = 900;

    const caption = document.createElement("span");
    caption.textContent = title;

    button.append(image, caption);

    button.addEventListener("click", () => {
        lightboxImage.src = image.src;
        lightboxImage.alt = title;
        lightboxCaption.textContent = title;
        lightbox.showModal();
    });

    gallery.append(button);
});

document.getElementById("close-lightbox")
    .addEventListener("click", () => lightbox.close());

lightbox.addEventListener("click", event => {
    if (event.target === lightbox) {
        lightbox.close();
    }
});

const libraryGrid = document.getElementById("library-grid");

for (let version = 1; version <= 7; version++) {
    const suffix = version === 1 ? "" : "_V" + version;
    const filename =
        "BlueCore_Archon_Kali_Library" + suffix + ".json";

    const card = document.createElement("article");
    card.className = "panel library-card";

    const title = document.createElement("h3");
    title.textContent = "Command Library V" + version;

    const description = document.createElement("p");
    description.textContent = "Importable Archon JSON profiles.";

    const link = document.createElement("a");
    link.className = "button";
    link.href = repository + "/raw/refs/heads/main/ArchonLibrary/" + filename;
    link.textContent = "Download JSON";

    card.append(title, description, link);
    libraryGrid.append(card);
}

document.querySelectorAll(".copy").forEach(button => {
    button.addEventListener("click", async () => {
        const code = button.parentElement.querySelector("code");

        try {
            await navigator.clipboard.writeText(code.textContent);
            button.textContent = "Copied!";
        } catch {
            button.textContent = "Select text to copy";
        }

        setTimeout(() => {
            button.textContent = "Copy";
        }, 2000);
    });
});
