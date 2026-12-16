package com.covoit.dao;

import com.covoit.model.PointRendezVous;
import jakarta.persistence.EntityManager;
import jakarta.persistence.TypedQuery;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class PointRendezVousDaoTest {

    @Mock EntityManager em;
    @Mock TypedQuery<PointRendezVous> query;
    @InjectMocks PointRendezVousDao dao;

    private static PointRendezVous point(String nom, Double lat, Double lon) {
        PointRendezVous p = new PointRendezVous();
        p.setNom(nom);
        p.setLatitude(lat);
        p.setLongitude(lon);
        return p;
    }

    private void pointsActifs(PointRendezVous... points) {
        when(em.createQuery(anyString(), eq(PointRendezVous.class))).thenReturn(query);
        when(query.getResultList()).thenReturn(List.of(points));
    }

    @Test
    void retourneLePointLePlusProche() {
        pointsActifs(
            point("Gare", 49.2580, 4.0240),
            point("Campus", 49.2440, 4.0620),
            point("Cathedrale", 49.2535, 4.0340));

        assertEquals("Campus", dao.trouverPlusProche(49.2450, 4.0600).getNom());
    }

    @Test
    void ignoreLesPointsSansCoordonnees() {
        pointsActifs(
            point("Inconnu", null, null),
            point("Gare", 49.2580, 4.0240));

        assertEquals("Gare", dao.trouverPlusProche(49.2450, 4.0600).getNom());
    }

    @Test
    void sansCoordonneesRetourneLePremierPoint() {
        pointsActifs(
            point("A", null, null),
            point("B", null, 4.0));

        assertEquals("A", dao.trouverPlusProche(49.0, 4.0).getNom());
    }
}
