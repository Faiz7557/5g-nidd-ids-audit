"""Daftar pustaka (APA 7). Markup: *miring*. Diurutkan otomatis menurut abjad.

Status verifikasi tiap entri ada di README.md bagian "Sumber". Jangan menambah entri
yang belum dibaca atau belum dicek metadatanya.
"""

REFS = [
    "3rd Generation Partnership Project. (t.t.). *Security architecture and procedures for 5G system* "
    "(3GPP TS 33.501). https://www.3gpp.org/dynareport/33501.htm",
    "Abraheem, A. S. A., Arhoumah, A. S. R., Fokla, H. S. A., & Basheer, M. M. A. (2026). Feature-selected machine "
    "learning for 5G intrusion detection: Leakage-aware evaluation and sensitivity to sequence metadata in 5G-NIDD. "
    "*Wadi Alshatti University Journal of Pure and Applied Sciences, 4*(2). https://doi.org/10.63318/waujpasv4i2_14",
    "Ahmad, I., Kumar, T., Liyanage, M., Okwuibe, J., Ylianttila, M., & Gurtov, A. (2018). Overview of 5G security "
    "challenges and solutions. *IEEE Communications Standards Magazine, 2*(1), 36-43. "
    "https://doi.org/10.1109/MCOMSTD.2018.1700063",
    "Apruzzese, G., Laskov, P., & Schneider, J. (2023). SoK: Pragmatic assessment of machine learning for network "
    "intrusion detection. Dalam *2023 IEEE 8th European Symposium on Security and Privacy (EuroS&P)* (hlm. 592-614). "
    "IEEE. https://doi.org/10.1109/EuroSP57164.2023.00042",
    "Arp, D., Quiring, E., Pendlebury, F., Warnecke, A., Pierazzi, F., Wressnegger, C., Cavallaro, L., & Rieck, K. "
    "(2022). Dos and don'ts of machine learning in computer security. Dalam *31st USENIX Security Symposium* "
    "(hlm. 3971-3988). USENIX Association. https://www.usenix.org/conference/usenixsecurity22/presentation/arp",
    "Axelsson, S. (2000). The base-rate fallacy and the difficulty of intrusion detection. *ACM Transactions on "
    "Information and System Security, 3*(3), 186-205. https://doi.org/10.1145/357830.357849",
    "Bisnis.com. (2026, 26 Januari). *Komdigi targetkan jaringan 5G cakup 8,5% luas permukiman pada 2026*. "
    "https://teknologi.bisnis.com/read/20260126/101/1947287/komdigi-targetkan-jaringan-5g-cakup-85-luas-permukiman-"
    "pada-2026",
    "Bouke, M. A., & Abdullah, A. (2024). An empirical assessment of ML models for 5G network intrusion detection: "
    "A data leakage-free approach. *e-Prime: Advances in Electrical Engineering, Electronics and Energy, 8*, 100590. "
    "https://doi.org/10.1016/j.prime.2024.100590",
    "Breiman, L. (2001). Random forests. *Machine Learning, 45*(1), 5-32. https://doi.org/10.1023/A:1010933404324",
    "Breiman, L., Friedman, J. H., Olshen, R. A., & Stone, C. J. (1984). *Classification and regression trees*. "
    "Wadsworth.",
    "Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. Dalam *Proceedings of the 22nd ACM "
    "SIGKDD International Conference on Knowledge Discovery and Data Mining* (hlm. 785-794). ACM. "
    "https://doi.org/10.1145/2939672.2939785",
    "Chicco, D., & Jurman, G. (2020). The advantages of the Matthews correlation coefficient (MCC) over F1 score and "
    "accuracy in binary classification evaluation. *BMC Genomics, 21*, 6. https://doi.org/10.1186/s12864-019-6413-7",
    "Cloudflare. (2026). *2025 Q4 DDoS threat report: A record-setting 31.4 Tbps attack caps a year of massive DDoS "
    "assaults*. https://blog.cloudflare.com/ddos-threat-report-2025-q4/",
    "Engelen, G., Rimmer, V., & Joosen, W. (2021). Troubleshooting an intrusion detection dataset: The CICIDS2017 "
    "case study. Dalam *2021 IEEE Security and Privacy Workshops (SPW)* (hlm. 7-12). IEEE. "
    "https://doi.org/10.1109/SPW53761.2021.00009",
    "Ericsson. (2025). *Ericsson mobility report, November 2025*. "
    "https://www.ericsson.com/en/reports-and-papers/mobility-report/reports/november-2025",
    "Flood, R., Engelen, G., Aspinall, D., & Desmet, L. (2024). Bad design smells in benchmark NIDS datasets. Dalam "
    "*2024 IEEE 9th European Symposium on Security and Privacy (EuroS&P)*. IEEE. "
    "https://ieeexplore.ieee.org/document/10629000",
    "Geirhos, R., Jacobsen, J.-H., Michaelis, C., Zemel, R., Brendel, W., Bethge, M., & Wichmann, F. A. (2020). "
    "Shortcut learning in deep neural networks. *Nature Machine Intelligence, 2*(11), 665-673. "
    "https://doi.org/10.1038/s42256-020-00257-z",
    "Grinsztajn, L., Oyallon, E., & Varoquaux, G. (2022). Why do tree-based models still outperform deep learning on "
    "typical tabular data? Dalam *Advances in Neural Information Processing Systems 35 (Datasets and Benchmarks "
    "Track)*. https://arxiv.org/abs/2207.08815",
    "Infobank. (2026). *BSSN ungkap 5,2 miliar anomali trafik internet, mayoritas berpotensi jadi ransomware*. "
    "Infobanknews. https://infobanknews.com/bssn-ungkap-52-miliar-anomali-trafik-internet-mayoritas-berpotensi-jadi-"
    "ransomware",
    "International Telecommunication Union. (2000). *TMN management functions* (Rekomendasi ITU-T M.3400). ITU-T.",
    "Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. "
    "*Patterns, 4*(9), 100804. https://doi.org/10.1016/j.patter.2023.100804",
    "Kaufman, S., Rosset, S., Perlich, C., & Stitelman, O. (2012). Leakage in data mining: Formulation, detection, "
    "and avoidance. *ACM Transactions on Knowledge Discovery from Data, 6*(4), 1-21. "
    "https://doi.org/10.1145/2382577.2382579",
    "Lanvin, M., Gimenez, P.-F., Han, Y., Majorczyk, F., Mé, L., & Totel, É. (2023). Errors in the CICIDS2017 "
    "dataset and the significant differences in detection performances it makes. Dalam *Risks and Security of "
    "Internet and Systems (CRiSIS 2022)* (hlm. 18-33). Springer. https://doi.org/10.1007/978-3-031-31108-6_2",
    "Layeghy, S., & Portmann, M. (2023). Explainable cross-domain evaluation of ML-based network intrusion detection "
    "systems. *Computers & Electrical Engineering, 108*, 108692. https://doi.org/10.1016/j.compeleceng.2023.108692",
    "Lassoued, N., Filali, I., & Ejbali, R. (2026). Supervised machine learning-based intrusion detection for 5G "
    "networks: Evaluation on the 5G-NIDD dataset. *Computers, 15*(6), 362. https://doi.org/10.3390/computers15060362",
    "McHugh, J. (2000). Testing intrusion detection systems: A critique of the 1998 and 1999 DARPA intrusion "
    "detection system evaluations as performed by Lincoln Laboratory. *ACM Transactions on Information and System "
    "Security, 3*(4), 262-294. https://doi.org/10.1145/382912.382923",
    "Northcutt, C. G., Athalye, A., & Mueller, J. (2021). Pervasive label errors in test sets destabilize machine "
    "learning benchmarks. Dalam *Proceedings of the Neural Information Processing Systems Track on Datasets and "
    "Benchmarks*. https://arxiv.org/abs/2103.14749",
    "OpenArgus. (t.t.). *ra(1): Argus client manual*. Diakses 30 November 2026, dari "
    "https://github.com/openargus/clients/blob/master/man/man1/ra.1",
    "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., "
    "Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, É. "
    "(2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research, 12*, 2825-2830.",
    "Ring, M., Wunderlich, S., Scheuring, D., Landes, D., & Hotho, A. (2019). A survey of network-based intrusion "
    "detection data sets. *Computers & Security, 86*, 147-167. https://doi.org/10.1016/j.cose.2019.06.005",
    "Samarakoon, S., Siriwardhana, Y., Porambage, P., Liyanage, M., Chang, S.-Y., Kim, J., Kim, J., & Ylianttila, M. "
    "(2022a). *5G-NIDD: A comprehensive network intrusion detection dataset generated over 5G wireless network* "
    "(arXiv:2212.01298). https://doi.org/10.48550/arXiv.2212.01298",
    "Samarakoon, S., Siriwardhana, Y., Porambage, P., Liyanage, M., Chang, S.-Y., Kim, J., Kim, J., & Ylianttila, M. "
    "(2022b). *5G-NIDD* [Dataset]. University of Oulu, Fairdata Etsin. Diakses 1 Desember 2026, dari "
    "https://doi.org/10.23729/e80ac9df-d9fb-47e7-8d0d-01384a415361",
    "Siriwardhana, Y., Samarakoon, S., Porambage, P., Liyanage, M., Chang, S.-Y., Kim, J., Kim, J., & Ylianttila, M. "
    "(2025). Descriptor: 5G wireless network intrusion detection dataset (5G-NIDD). *IEEE Data Descriptions, 2*, "
    "358-369. https://doi.org/10.1109/IEEEDATA.2025.3592888",
    "Sommer, R., & Paxson, V. (2010). Outside the closed world: On using machine learning for network intrusion "
    "detection. Dalam *2010 IEEE Symposium on Security and Privacy* (hlm. 305-316). IEEE. "
    "https://doi.org/10.1109/SP.2010.25",
    "Tavallaee, M., Bagheri, E., Lu, W., & Ghorbani, A. A. (2009). A detailed analysis of the KDD CUP 99 data set. "
    "Dalam *2009 IEEE Symposium on Computational Intelligence for Security and Defense Applications (CISDA)* "
    "(hlm. 1-6). IEEE. https://doi.org/10.1109/CISDA.2009.5356528",
    "trungdatrung. (2026). *5G_IDS_Project* [Repositori GitHub, belum melalui peer review]. "
    "https://github.com/trungdatrung/5G_IDS_Project",
    "Uccello, F., & Nadjm-Tehrani, S. (2026). *Feature attribution in 5G intrusion detection: A statistical vs. "
    "logic-based comparison* (arXiv:2509.10206v2). https://arxiv.org/abs/2509.10206",
]


def sorted_refs():
    """Urut abjad; entri yang diawali angka (3GPP) di akhir."""
    return sorted(REFS, key=lambda r: (r[0].isdigit(), r.lower().replace("*", "")))
