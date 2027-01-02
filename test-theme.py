from playwright.sync_api import sync_playwright
from tests.shared import errors
from tests.package import check_installer,check_project_assets,check_discovery_metadata,check_overviews
from tests.loading import check_loading_handoff
from tests.appearance import check_appearance
from tests.lighting import check_lighting
from tests.effects import check_effects
from tests.solar import check_solar
from tests.localization import check_locales,check_language_switch
from tests.interactions import check_drag_and_size,check_expression_rules,check_expression_interactions,check_expression_gallery
from tests.voice import check_lipsync,check_speech_rendering,check_voices,check_sound
from tests.models import check_duty_models
from tests.workspace import check_workspace


def main():
    check_installer()
    check_project_assets()
    check_discovery_metadata()
    check_overviews()
    check_locales()
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='chrome',headless=True,args=['--enable-unsafe-swiftshader','--disable-audio-output'])
        check_loading_handoff(browser)
        check_appearance(browser)
        check_lighting(browser)
        check_effects(browser)
        check_solar(browser)
        check_language_switch(browser)
        check_drag_and_size(browser)
        check_expression_rules(browser)
        check_expression_interactions(browser)
        check_expression_gallery(browser)
        check_lipsync(browser)
        check_duty_models(browser)
        check_speech_rendering(browser)
        check_voices(browser)
        check_sound(browser)
        check_workspace(browser)
        browser.close()
    assert not errors,errors
    print('PASS')


if __name__=='__main__':
    main()
