package com.covoit.dao;

import jakarta.persistence.EntityManager;
import jakarta.persistence.TypedQuery;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class NotationDaoTest {

    @Mock EntityManager em;
    @Mock TypedQuery<Double> query;
    @InjectMocks NotationDao dao;

    @BeforeEach
    void setUp() {
        when(em.createQuery(anyString(), eq(Double.class))).thenReturn(query);
        when(query.setParameter(anyString(), any())).thenReturn(query);
    }

    @Test
    void moyenneArrondieAUneDecimale() {
        when(query.getSingleResult()).thenReturn(11.0 / 3); // 3.666...
        assertEquals(3.7, dao.calculerMoyenne(1L));
    }

    @Test
    void moyenneSansNoteVautZero() {
        when(query.getSingleResult()).thenReturn(null);
        assertEquals(0.0, dao.calculerMoyenne(1L));
    }
}
