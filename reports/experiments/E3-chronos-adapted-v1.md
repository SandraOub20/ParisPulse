## Méthode d'adaptation de Chronos-v1

Les poids pré-entraînés de Chronos-2 restent gelés. Pour chaque cas, des
pseudo-prévisions à origines glissantes sont produites à l'intérieur de
l'historique local autorisé. Les résidus observés servent à estimer des
corrections additives pour trois plages horaires locales : matin (6–11 h),
soir (17–22 h) et autres heures. À 72 h et 168 h, l'adaptation utilise
séparément les trois plages lorsque suffisamment de données sont disponibles ;
à 24 h, une correction globale unique est utilisée. Les corrections sont
réduites vers l'identité par une régression ridge régularisée : la force est
fixée à 8 à 24 h, contre 4 à 72 h et 168 h. À 72 h et 168 h, une correction de plage nécessite au moins
8 résidus d'entraînement et 5 résidus de validation ; sinon elle conserve la
correction globale. Les corrections sont apprises sur 70 % des origines
glissantes et validées sur les 30 % les plus récentes. Une correction n'est
conservée pour une plage que si elle améliore à la fois MAE et RMSE sur cette validation ;
dans le cas contraire, la correction globale ou l'identité est conservée. La
correction appliquée est affine, `max(0, a × prévision + b)`, puis bornée à zéro.
L'évaluation E4 mesure ensuite sa performance sur les cibles E3.

*Portée historique :* ce rapport décrit la variante v1 implémentée par
`Chronos2Calibrator`. Dans le dépôt actuel, la variante `adapted` de
`predict_24h` utilise désormais adapted-v2 ; les scores ci-dessous proviennent
des prédictions v1 conservées dans les fichiers E3.

# Comparaison Chronos frozen vs adapted

**Expérience :** EXP-E3 · nouveaux sites · validation · snapshot `hist-20261117`

Les variantes sont évaluées sur les mêmes populations : 300 cas et 7 180 heures
comparées à 24 h d'historique, puis 305 cas et 7 300 heures à 72 h et 168 h.
La couverture est identique entre les variantes pour chaque budget.

| Historique local | MAE frozen | MAE adapted | Écart MAE | RMSE frozen | RMSE adapted | Écart RMSE | R² frozen | R² adapted |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 24 h | 26,09 | 26,21 | +0,12 | 57,41 | 57,77 | +0,37 | 0,294 | 0,285 |
| 72 h | 22,83 | 23,23 | +0,40 | 52,27 | 52,07 | −0,20 | 0,418 | 0,423 |
| 168 h | 19,67 | 19,92 | +0,26 | 47,62 | 47,56 | −0,06 | 0,517 | 0,518 |



## Conclusion

Chronos adapted n'améliore pas la MAE, quel que soit le budget. À 72 h et 168 h,
la RMSE et le R² progressent très légèrement, mais ces gains restent faibles. À
24 h, adapted est moins bon sur la MAE, la RMSE et le R². Si la MAE est le
critère prioritaire, Chronos frozen reste préférable.

Sources : [scores E4](../../data/evaluation/proto-v1/EXP-E3/scores.csv) et
[scores par compteur](../../data/evaluation/proto-v1/EXP-E3/scores_by_counter.csv).
