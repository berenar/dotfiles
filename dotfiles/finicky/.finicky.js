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
      match: [
        /(^|\.)mvst\.(co|dev)$/,
        /(^|\.)clients-mvst\.co$/,
        "mvst.awsapps.com/*",
        "mvst-jf.sentry.io/*",
        /(^|\.)freework\.com$/,
        /(^|\.)factorialhr\.com$/,
        /(^|\.)loom\.com$/,
        /(^|\.)storyblok\.com$/,
        (url) => url.host === "linear.app" && /^\/mvst(\/|$)/.test(url.pathname),
        (url) => url.host === "github.com" && /^\/mvstgmbh(\/|$)/i.test(url.pathname),
      ].map((pattern) =>
        pattern instanceof RegExp ? (url) => pattern.test(url.host) : pattern,
      ),
      browser: { name: "Google Chrome", profile: "Profile 4" },
    },
    {
      match: [
        /(^|\.)kartenmacherei\.(de|atlassian\.net|pagerduty\.com)$/,
        /(^|\.)celebrate\.company$/,
        "celebrate.awsapps.com/*",
        /\.grafana-workspace\.eu-central-1\.amazonaws\.com$/,
        /(^|\.)amplitude\.com$/,
        /(^|\.)swarmia\.com$/,
        /(^|\.)rosemood\.fr$/,
        (url) => url.host === "linear.app" && /^\/celebrate(\/|$)/.test(url.pathname),
        (url) => url.host === "github.com" && /^\/kartenmacherei(\/|$)/i.test(url.pathname),
      ].map((pattern) =>
        pattern instanceof RegExp ? (url) => pattern.test(url.host) : pattern,
      ),
      browser: { name: "Google Chrome", profile: "Profile 5" },
    },
    {
      match: (url) => /(^|\.)aws\.amazon\.com$/.test(url.host),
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
