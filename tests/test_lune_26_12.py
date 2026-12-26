"""(26/12) « Et si la Lune disparaissait d'un coup ? » : chaque défaut vu à l'image, avec ses vraies phrases."""
import json
import unittest
from unittest import mock

from robot import chronologie, controle, explication, schemas

PH = ["Et si la Lune disparaissait d'un coup ?",
      "Sans elle, les marées océaniques diminueraient fortement et l'axe terrestre perdrait son stabilisateur.",
      "En quelques secondes, l'obscurité nocturne deviendrait bien plus profonde sans son reflet lumineux.",
      "L'attraction gravitationnelle lunaire s'éteindrait instantanément, coupant net la principale force des marées.",
      "La gravité à la surface de la Lune est de 1,62 m/s², soit 6 fois inférieure à celle de la Terre.",
      "Dès les jours suivants, le Soleil générerait seul de faibles marées réduites à environ 40 % de leur amplitude.",
      "En temps normal, les marées engendrent des frottements dissipant l'énergie cinétique de rotation de la Terre sous forme de chaleur.",
      "Sans le freinage principal de la Lune, le ralentissement de la rotation terrestre s'atténuerait fortement.",
      "Au fil des siècles, la durée de nos journées n'augmenterait presque plus.",
      "Sur des millions d'années, l'inclinaison de l'axe terrestre de 23,44° commencerait à dériver lentement.",
      "Cette instabilité géante de l'axe terrestre déréglerait le rythme habituel des saisons sur notre planète.",
      "Le climat mondial subirait alors des variations chaotiques et extrêmes à très long terme.",
      "Avec seulement 1 % de la masse terrestre, la Lune assurait un équilibre vital.",
      "Penses-tu qu'une civilisation humaine pourrait survivre sur une Terre sans Lune ? Dis-le en commentaire !"]


class TestLune(unittest.TestCase):
    def test_un_angle_n_est_pas_une_temperature(self):
        self.assertEqual(schemas.legende(PH[9], "axe", ""), ("23,44 °", "L'axe de la Terre"))
        self.assertIn("°C", explication.planche_chiffre("La température chuterait de 10 °C en un an.")["infos"][0]["valeur"].replace(" ", ""))

    def test_le_conditionnel_est_un_verbe(self):
        for p in PH[1:12]:
            self.assertTrue(chronologie.a_un_verbe(p), p)
        for nom in ("portrait", "extrait", "attrait", "retrait", "souhait", "lait", "secret"):
            self.assertFalse(chronologie.au_conditionnel(nom), nom)
        self.assertFalse(chronologie.a_un_verbe("Un portrait géant de la planète."))

    def test_chaque_phenomene_est_dessine(self):
        s = dict(format="et_si", titre=PH[0], phrases=[dict(ecrit=p, voix=p) for p in PH])
        pl = schemas.dessiner([dict(explication.planche_mot(p), phrases=[k]) for k, p in enumerate(PH[:-1])], s)
        par = {p["phrases"][0]: (p["forme"], p.get("scene"), p.get("etat")) for p in pl}
        self.assertEqual({k: par[k][1:] for k in (3, 6, 7, 8, 9, 10, 11)},
                         {3: ("lune", "stop"), 6: ("rotation", "ralentit"), 7: ("rotation", "libre"), 8: ("jour", ""), 9: ("axe", ""),
                          10: ("axe", "vacille"), 11: ("thermo", "deregle")})
        self.assertNotIn("GRAVITATIONNELLE", json.dumps(pl, ensure_ascii=False))

    def test_l_ajout_reste_dans_le_scenario(self):
        s = lambda: dict(format="et_si", titre=PH[0], phrases=[dict(ecrit=p, voix=p) for p in PH[:4] + PH[-1:]])   # noqa: E731
        rep = dict(ajouts=[dict(ecrit=PH[4], apres=3), dict(ecrit=PH[8], apres=3)])
        with mock.patch("robot.ia.demander_json", return_value=(rep, "x")):
            a, b, h = s(), s(), dict(s(), format="histoire")
            controle.controle_texte_ajout(a, [], lambda *x: None)
            controle.controle_texte_ajout(b, [], lambda *x: None, strict=False)
            controle.controle_texte_ajout(h, [], lambda *x: None)
        self.assertEqual([p["ecrit"] for p in a["phrases"] if p.get("ajout")], [PH[8]])
        self.assertEqual(len(b["phrases"]), 7)                       # dernier essai : mieux vaut une phrase juste qu'une vidéo trop courte
        self.assertEqual(len(h["phrases"]), 7)


if __name__ == "__main__":
    unittest.main()
