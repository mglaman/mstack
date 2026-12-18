---
name: drupal-engineer
description: >
  Drupal engineering rules and gotchas for writing, testing, and reviewing
  Drupal core or contrib code: caching, services, config, plugins, Drush,
  test harnesses, scratch sites, and support for older core versions. Load it
  whenever the code is Drupal, on top of the user's engineering skill if they
  have one.
---

# Drupal engineering

If the user has an engineering skill, load it too. It covers how to approach the work. This skill covers the Drupal facts that change what the code should be. Write for the latest core version the module supports.

## Code

- **Cache metadata isn't optional.** Every render element or response that varies by data needs cache tags and contexts. Missing metadata is a production bug, not a performance issue.
- **Cache contexts say how Drupal keys its own cache, not whether a result can be shared.** A shared cache in front of Drupal works like a reverse proxy: it keys on the URL alone and never runs access checks. Core sends `Cache-Control: public` only when the page cache policy allows it. A route that needs a permission depends on who asked, even when its metadata has no contexts.
- **Services over statics.** Never call `\Drupal::service()` in a class that can take the service through its constructor.
- **State is a cache collector.** The first `get()` in a request loads every cached State value, and later reads use that copy. Put a value that must reflect a save from another request, such as a revision a form compares, in a key-value collection.
- **Services that need an optional module:** register them in the service provider's `register()`, only when `container.modules` has that module. Don't define them in `services.yml` and remove them in `alter()`: Symfony loads the classes first. Don't load a second YAML file.
- **Plugin derivatives set their own label,** as core's derivers do. Don't fall back to the base plugin's label.
- **Drupal has no log level threshold.** dblog and syslog write every severity, so lowering the level doesn't cut log volume. Remove the log, or log only when the condition changes.
- **Config import skips schema constraints.** `ConfigImporter` doesn't validate constraints unless the config entity is `FullyValidatable`. Add a `ConfigEvents::IMPORT_VALIDATE` subscriber for rules that must hold on import.
- **Config schema sequences can use named keys.** `Sequence` is backed by `ItemList`, which allows string keys. A named-key sequence isn't a bug.
- **Attributes over annotations.** Core discovers entity type attributes only from 11.1. While a module still supports older core, keep the annotation next to the attribute.

### Drush

- `name` is a reserved log context key and replaces the level label. Use another key.
- After editing a command class, run `drush cache:rebuild` before you trust a "no commands defined" error.
- A required prompt under a pipe throws a bare "Required." Guard interact hooks with `stream_isatty(STDIN)`.
- To support both `dr` and Drush 13, put the whole command in `src/Command` and add a thin subclass in `src/Drush/Commands` that repeats `#[AsCommand]`. Devel does this: https://gitlab.com/drupalspoons/devel/-/merge_requests/286

### Coding standards

- A docblock summary is one line of 80 characters or fewer. Reflowing it onto two lines fails PHPCS.
- A URL in `@deprecated`, `@see`, or `trigger_error()` must be `https://www.drupal.org/project/<project>/issues/<id>`. A git.drupalcode.org URL fails PHPCS.

## Tests

- **Use the right harness.** Unit tests for logic, kernel tests for Drupal integration, functional tests only when you need a browser.
- **Find the tests a change affects** by grepping `tests/` for the changed class name and its service ID. Functional tests often fetch a service from the container by ID.
- **Fetch the latest target branch before you trust a local run.** A stale checkout can pass a test that CI fails.
- **Run the tests on the lowest core version you declare.** CI's default jobs may not cover it. When you change `core_version_requirement`, run the affected test classes on a scratch site at the new minimum before you ask for review.
- **Kernel tests can't prove a dependency is optional.** They load classes from modules that aren't installed. To show it, use a scratch site: install with the other module off, rebuild caches, enable it, uninstall it, and rebuild again.
- **Access tests use neutral fixture values,** such as `/about-us`, not the attack value from the report, so permission is the only thing that differs.
- **Kernel tests can't submit forms yet.** `HttpKernelUiHelperTrait` builds the form `#action` from the boot request, so forms post to `/`, and the static `FormState` errors block saves after one rejected submit. Override `getDefaultDriverInstance()` with an `HttpKernelBrowser` whose `doRequest()` clears form errors and runs on an empty request stack. Core tracks this in https://www.drupal.org/i/3566881.

### Scratch sites

Build a throwaway site in a temp directory when the workspace site can't show the behavior, such as an update path or an uninstall:

```bash
composer create-project drupal/recommended-project site
cd site && composer require drush/drush
vendor/bin/drush site:install minimal -y \
  --db-url=sqlite://localhost/sites/default/files/.ht.sqlite
```

- Run `vendor/bin/drush` directly. `php vendor/bin/drush` prints the shell wrapper and exits 0 without installing anything.
- Get one site working, and check that `settings.php` exists, before you build several.
- Keep the SQLite path relative. An absolute temp path can pass the 128-character database name limit.
- Start `php -S` with an absolute router path. A relative one runs the first request from the wrong directory, discovery finds nothing, and the empty plugin list gets cached until the next rebuild.

### Update paths

Run the upgrade before you question a failure someone reports from one.

1. Install the old release, then swap in the new code with `git archive <sha> | tar -x`.
2. Copy the SQLite file between scenarios so each starts clean.
3. Log in before the swap. Anonymous requests hide container failures. Add a cache-busting query string.
4. Run `drush updb`.

A removed service class leaves a stored container that refers to it. `Container::get()` resets its loading state only on `\Exception`, and a missing class throws `\Error`, so logged-in requests return 500 with a false `ServiceCircularReferenceException`. `drush updb` and `update.php` flush the container. `updb --no-cache-clear` and calling the hook directly don't, which is when the hook needs `invalidateContainer()`.

## Pre-release modules

No update or post-update hooks before a module's first stable release. A beta means the schema isn't stable yet, so it can change without an upgrade path.

- Ship new config keys in `config/install` or `config/optional` only. Code reads a missing key on an existing site as its default.
- Put each new key, and each new optional config that existing sites won't get, in the release notes, so site owners can set it or add it by hand.
- Don't ask for an update hook when reviewing a beta module.

## Supporting a new core major

Keep a module's own compatibility separate from its dependencies'. Finish and test the module with patched dependencies, and report what still stops it from installing.

## Supporting the previous core major

The previous-major CI job catches what current core doesn't:

- It runs PHPUnit 9, which ignores `#[Group]`, `#[CoversClass]`, and `#[DataProvider]`. Add the docblock tags too. A test class with no `@group` fails discovery for the whole job.
- Drupal 10 never calls `#[Hook]` classes. Add a procedural hook marked `#[LegacyHook]` that calls the class.
- `OPT_IN_TEST_PREVIOUS_MAJOR` alone creates manual jobs. `_AUTORUN_PREVIOUS_MAJOR` makes them run.

Dropping a major once it's out of security support is fine, even in an RC. See `drupalorg-release` for the release note.
