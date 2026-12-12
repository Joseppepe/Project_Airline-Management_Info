# Project_Airline-Management_Info

Grup: Kashish Chand, Joseph Brando Quizhpe, Laura Verdugo i Ferran Arbusà

# Versió 1
Aquesta entrega desenvolupa el codi en Python per a la gestió d'informació d'aerolínies. El sistema permet estructurar les dades d'una companyia aèria —nom, flota d'avions i operacions de vol— mitjançant la creació de les classes 'Aircraft', 'Flight' i 'Airline', incorporant la lectura i persistència de dades des de fitxers de text. El projecte culmina amb la implementació d'una interfície gràfica d'usuari (GUI) construïda amb Tkinter, que integra visualitzadors de dades i un gràfic interactiu generat amb Matplotlib per analitzar la distribució de vols en l'aire per cada hora del dia.

Link vídeo: https://youtu.be/hurda91ajKo

# Versió 2
Aquesta entrega amplia l'aplicació per resoldre l'assignació diària dels avions disponibles als vols programats d'una aerolínia. El sistema incorpora la gestió d'aeroports amb les seves coordenades geogràfiques i amplia les classes 'Aircraft' i 'Flight' per registrar la ubicació de la flota i l'estat de cada operació, generant un nou fitxer amb la posició final dels aparells per a la jornada següent. El nucli del desenvolupament consisteix a implementar dos algoritmes d'assignació independents —un de vol únic diari i un altre que permet enllaçar fins a dos vols consecutius— segons la capacitat i la disponibilitat horària. Finalment, s'amplia la interfície gràfica en Tkinter per gestionar els nous processos, mostrar els vols assignats o descartats i integrar nous gràfics per comparar l'eficàcia horària d'ambdós algoritmes i visualitzar les rutes de cada avió sobre un mapa.

Link vídeo: https://youtu.be/FVD7-eaGsBk

# Versió 3
Aquesta entrega optimitza l'assignació de la flota i incorpora l'anàlisi econòmica de les operacions de l'aerolínia. El sistema introdueix un tercer algoritme d'assignació (Algoritme C) que permet endarrerir la sortida d'un vol fins a un màxim de 180 minuts per garantir el marge mínim de dues hores entre escales i maximitzar l'aprofitament de cada avió. Per avaluar la rendibilitat de cada estratègia, l'aplicació llegeix els paràmetres econòmics des del fitxer 'costs.txt' i les taxes específiques de cada aeroport, calculant els beneficis nets a partir dels ingressos per passatger i les despeses de tripulació, combustible i taxes aeroportuàries. Finalment, s'amplia la interfície gràfica per editar els costos en temps real, comparar el rendiment financer dels tres algoritmes i exportar en format PDF A4 el pla de vol diari i el balanç econòmic detallat de qualsevol avió seleccionat.

Link vídeo:https://youtu.be/w1I2ZttoVD8

# Versió 4
Aquesta entrega incorpora noves funcionalitats de gestió operativa i visualització interactiva a l'aplicació. El sistema amplia la classe 'Aircraft' per registrar l'estat operatiu de cada aparell i permet simular avaries o tasques de manteniment (AOG) des de la interfície gràfica, excloent automàticament els avions afectats i reassignant els seus vols a la resta de la flota disponible. A més, s'integra un mapa geogràfic interactiu generat amb Matplotlib a partir de les coordenades dels aeroports per visualitzar les rutes assignades —diferenciant visualment els vols puntuals dels endarrerits— amb opció d'alternar amb el gràfic de trànsit per hores, renovant alhora tot el disseny de la interfície amb una paleta de colors pastel per millorar-ne la claredat i l'experiència d'ús.

Link vídeo:
