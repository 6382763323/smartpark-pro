# SmartPark Pro — Hackathon Presentation

`SmartPark_Pro_Presentation.pptx` is a 17-slide, 16:9 PowerPoint deck covering:

1. Title / overview
2. Problem statement
3. Solution overview
4. Technology stack
5. System architecture
6. Users, roles and security
7. Vehicle entry workflow
8. Vehicle exit and billing workflow
9. Parking fee logic (with chart)
10. Attendant dashboard (screenshot)
11. Manager dashboard (screenshot)
12. Visual parking map (screenshot)
13. Parking history and receipt (screenshot)
14. Standout features
15. Testing and validation
16. How to run + demo credentials
17. Closing / thank you

## Regenerate the deck

```powershell
python presentation/create_presentation.py
```

Requires `python-pptx` and `Pillow`:

```powershell
pip install python-pptx Pillow
```

Real application screenshots used in the deck live in `presentation/assets/`.
