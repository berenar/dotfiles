export default {
  defaultBrowser: {
    name: "Google Chrome",
    profile: "Profile 3",
  },
  handlers: [
    {
      match: /^https?:\/\/accounts\.google\.com\/o\/oauth2/,
      browser: "Google Chrome",
    },
    {
      match: /^https?:\/\/meet\.google\.com\//,
      browser: (url) => ({
        name: "Google Chrome",
        profile: "Profile 2",
        args: [
          "--app-id=kjgfgldnnfoeklkmfkjfagphfepbbdan",
          `--app-launch-url-for-shortcuts-menu-item=${url.toString()}`,
        ],
      }),
    },
    {
      match: /^https?:\/\/(localhost|127\.0\.0\.1)([:/]|$)/,
      browser: "Google Chrome",
    },
    {
      match: /(^|\.)notion\.so/,
      browser: "Notion",
    },
  ],
};
