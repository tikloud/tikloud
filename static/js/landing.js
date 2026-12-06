(() => {
  const THEME_KEY = "tikloud-theme";
  const root = document.documentElement;
  const themeMenu = document.querySelector("[data-theme-menu]");
  const themeSummary = themeMenu?.querySelector("summary");
  const themeInputs = document.querySelectorAll("[data-theme-choice-input]");
  const themeLabelTemplate =
    themeSummary?.dataset.themeLabelTemplate || "Theme: {choice}";
  const colorScheme = window.matchMedia("(prefers-color-scheme: dark)");

  const isValidChoice = (choice) =>
    choice === "light" || choice === "dark" || choice === "system";

  const setMetaThemeColor = (choice) => {
    const dark = choice === "dark" || (choice === "system" && colorScheme.matches);
    document.querySelectorAll('meta[name="theme-color"]').forEach((meta) => {
      meta.setAttribute("content", dark ? "#000000" : "#ffffff");
    });
  };

  const applyTheme = (choice) => {
    if (!isValidChoice(choice)) {
      return;
    }

    root.dataset.themeChoice = choice;
    if (choice === "light") {
      root.dataset.theme = "tikloud";
    } else if (choice === "dark") {
      root.dataset.theme = "tikloud-dark";
    } else {
      delete root.dataset.theme;
    }

    setMetaThemeColor(choice);
    themeInputs.forEach((input) => {
      input.checked = input.value === choice;
    });

    if (themeSummary) {
      const activeInput = document.querySelector(
        `[data-theme-choice-input][value="${choice}"]`
      );
      const choiceLabel = activeInput?.dataset.themeLabel || choice;
      const label = themeLabelTemplate.replace("{choice}", choiceLabel);
      themeSummary.setAttribute("aria-label", label);
      themeSummary.setAttribute("title", label);
    }
  };

  if (themeMenu && themeSummary) {
    applyTheme(root.dataset.themeChoice || "system");

    themeInputs.forEach((input) => {
      input.addEventListener("change", () => {
        if (!input.checked) {
          return;
        }
        applyTheme(input.value);
        try {
          localStorage.setItem(THEME_KEY, input.value);
        } catch (error) {}
        themeMenu.open = false;
        themeSummary.focus();
      });
    });

    colorScheme.addEventListener("change", () => {
      if ((root.dataset.themeChoice || "system") === "system") {
        applyTheme("system");
      }
    });
  }

  document
    .querySelectorAll("[data-mobile-menu], [data-theme-menu]")
    .forEach((details) => {
      if (!(details instanceof HTMLDetailsElement)) {
        return;
      }

      details.addEventListener("click", (event) => {
        if (event.target instanceof Element && event.target.closest("a")) {
          details.open = false;
        }
      });

      document.addEventListener("click", (event) => {
        if (details.open && event.target instanceof Node && !details.contains(event.target)) {
          details.open = false;
        }
      });

      document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && details.open) {
          details.open = false;
          details.querySelector("summary")?.focus();
        }
      });
    });
})();
