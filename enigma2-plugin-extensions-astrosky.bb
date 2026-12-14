SUMMARY = "AstroSky - astronomy for Enigma2: tonight's sky, planets, events, satellites, eclipses, space weather and news"
MAINTAINER = "Lululla"
SECTION = "extra"
PRIORITY = "optional"
LICENSE = "proprietary"

require conf/license/license-gplv2.inc

inherit allarch gitpkgv

SRCREV = "${AUTOREV}"
PV = "1.1+git${SRCPV}"
PKGV = "1.1+git${GITPKGV}"
VER = "1.1"
PR = "r0"

SRC_URI = "git://github.com/OwnerPlugins/astrosky.git;protocol=https;branch=main"

S = "${WORKDIR}/git"

FILES:${PN} = "/usr/*"

do_install() {
    cp -af --no-preserve=ownership ${S}/usr* ${D}/
}
