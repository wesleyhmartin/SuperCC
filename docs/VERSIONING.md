# SuperCC versioning policy

SuperCC uses MAJOR.MINOR.PATCH version numbers, such as 2.3.1.
This is a project-specific policy inspired by semantic versioning.

## Patch

Increase PATCH for bug fixes, corrections to existing behavior, and
documentation or packaging fixes that introduce no new user-facing features.
Reset neither MAJOR nor MINOR.

## Minor

Increase MINOR for one or two new, backward-compatible user-facing features. Include any accompanying bug fixes and reset PATCH to zero.

## Major

Increase MAJOR for a major change, a backward-incompatible change, or a
release with three or more distinct new user-facing features. Reset MINOR and
PATCH to zero. A change can warrant a major release on its own, for example
an incompatible settings format or a major redesign of the interface.

## Applying the policy

Count distinct capabilities that users can recognize, including substantial
improvements to existing capabilities. Group related changes
to the same capability together. Internal refactoring and documentation
changes do not count as new features. When a release crosses categories,
use the highest category that applies.

Before publishing, align the application version, installer version and
changelog heading. Record user-facing changes in CHANGELOG.md and use the
matching version for the release tag.

This policy is for developers and is not included in application bundles.
