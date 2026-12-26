# SPEC-009: explicit link-free JRE17 Linux artifact

Active Development specification for lasso-java #9 and Core #2267.

- J1: Add a separately requested Linux x64 JRE17.0.18+8 artifact named
  `lasso-java-17.0.18+8-linux-rust.tar.gz`. Preserve normal JRE17/21 packages,
  default manifest, current pins and publication conditions/permissions. No other host or
  version is qualified by this variant.
- J2: Build a separate input profile through the existing packager without
  changing ordinary admission. Before extracting that variant input, verify
  fresh/cached archive bytes against the exact Adoptium package checksum, or
  the exact official companion checksum when existing fallback metadata has
  no digest. Reject missing, malformed or mismatched checksums. Record verified
  digest/source in variant provenance; do not weaken or silently infer trust.
- J3: Materialize only an exact audited map of the 148 legal/<module> links as
  independent ordinary files with byte-identical license contents. Targets are
  regular java.base ASSEMBLY_EXCEPTION, ADDITIONAL_LICENSE_INFO, LICENSE and
  cldr.md. Reject every unlisted link, changed target, alias, special entry,
  collision, redirected target, unsupported size or count. Never write a link
  in the variant payload; keep all notices and default payload unchanged.
- J4: Use only USTAR regular-file/directory headers and numeric ownership.
  Preserve executable bits and prove the exact bin/java regular executable.
  Bound work to 16,384 entries and 1GiB with reserve for variant metadata.
- J5: Meaningful refusal tests plus actual Java17 version/capability probes in
  an isolated host. Rehearse the unmodified native Core parser and offline warm
  cache, including tamper refusal. Label local cold archive parsing and seeded
  cache fixtures honestly: unpublished cold network acquisition and public
  catalog adoption remain separate blocked gates. No Catalog trust change.
- J6: Spec-first signed immediate pushes, distinct exact review, develop PR,
  actual applicable gates, normal eligible merge and postmerge clean closure.
  No release, promotion, publication, default transition or live migration.

Local checkpoint: ten refusal/materialization/checksum cases pass on Node22.23.2;
normal Linux verification still sees the original 148 confined links. The variant
preserves every license byte, leaves normal artifact/default manifest unchanged,
and records verified official input SHA256
8b418e38cca87945858ae911988401720095eb671357d47437b4adb49c28dcab.
Unmodified Core3f0a21ff accepts its USTAR archive, runs Java17 twice and an actual
filesystem/SHA256/local-HTTP capability program with empty PATH, verifies offline
cache reuse, refuses changed payload and still refuses the normal linked archive.
Both input archive identities are checked before/after; cold network and
publication remain false. These are source/local-parser and seeded-cache proofs.

Delivery correction: the legacy release workflow filtered PR validation to the
release branch. Add develop to its PR filter so ordinary JRE17/21 host checks
actually register. Preserve its existing push filter, publication condition and
permissions. The new Linux native job passed at 2bcf9b7b; all current-head
applicable checks must be evaluated after this correction. No release action.
